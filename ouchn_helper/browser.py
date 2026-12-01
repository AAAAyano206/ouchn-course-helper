"""浏览器会话管理。

策略：复用用户机器上已经装好的 Edge / Chrome，不打包 Chromium。
这样打包出来的 exe 体积小得多，也不用用户额外下载浏览器。

Windows 10/11 自带 Edge，所以 `channel="msedge"` 是最省事的默认值。
"""

from __future__ import annotations

import contextlib
import json
import logging
from pathlib import Path
from typing import Callable, Optional

from . import config
from .endpoints import PORTAL_BASE

log = logging.getLogger(__name__)

# 自动探测顺序：优先系统已有浏览器，最后才用 Playwright 自带内核
CHANNEL_CANDIDATES = ("msedge", "chrome", "")


class BrowserError(RuntimeError):
    """浏览器启动失败，且信息已经足够给用户看。"""


class BrowserSession:
    """一个常驻的持久化浏览器上下文。

    - 使用 `launch_persistent_context`，登录 cookie 自动留在本地 profile 里，
      下次启动通常不用重新登录。
    - 所有 Playwright 调用都必须在同一个线程里，GUI 请放到工作线程。
    """

    def __init__(
        self,
        channel: str = "",
        headless: bool = False,
        on_log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.requested_channel = channel
        self.headless = headless
        self.on_log = on_log or (lambda _msg: None)
        self._playwright = None
        self._context = None
        self._page = None
        self.channel_used = ""

    # ------------------------------------------------------------------ 生命周期
    def _log(self, message: str) -> None:
        log.info(message)
        try:
            self.on_log(message)
        except Exception:  # noqa: BLE001 - 日志回调不应影响主流程
            pass

    def start(self) -> None:
        if self._context is not None:
            return
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:  # pragma: no cover - 取决于运行环境
            raise BrowserError(
                "缺少 Playwright。请运行 `pip install playwright`，"
                "或直接用打包好的 exe。"
            ) from exc

        self._playwright = sync_playwright().start()
        channels = [self.requested_channel] if self.requested_channel else list(CHANNEL_CANDIDATES)
        errors = []
        for channel in channels:
            try:
                self._context = self._launch(channel)
                self.channel_used = channel or "chromium"
                self._log("浏览器已启动：%s" % (channel or "Playwright 自带 Chromium"))
                self.restore_state()
                return
            except Exception as exc:  # noqa: BLE001 - 逐个渠道尝试
                errors.append("%s: %s" % (channel or "chromium", exc))
                self._log("渠道 %s 启动失败，换下一个" % (channel or "chromium"))
        self._shutdown_playwright()
        raise BrowserError(
            "没有可用的浏览器内核。请安装 Microsoft Edge 或 Google Chrome。\n"
            + "\n".join(errors[-2:])
        )

    def _launch(self, channel: str):
        kwargs = dict(
            user_data_dir=str(config.profile_dir()),
            headless=self.headless,
            locale="zh-CN",
            viewport={"width": 1280, "height": 860},
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"],
        )
        if channel:
            kwargs["channel"] = channel
        return self._playwright.chromium.launch_persistent_context(**kwargs)

    @property
    def context(self):
        self.start()
        return self._context

    def page(self):
        """返回当前活动页面。"""
        self.start()
        if self._page is not None and not self._page.is_closed():
            return self._page
        pages = [p for p in self._context.pages if not p.is_closed()]
        self._page = pages[0] if pages else self._context.new_page()
        return self._page

    def open(self, url: str):
        page = self.page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        return page

    # ------------------------------------------------------------------ 登录态持久化
    def _state_path(self) -> Path:
        return config.app_dir() / "storage_state.json"

    def save_state(self) -> bool:
        """把当前登录态（cookie + localStorage）落盘，重启后可恢复。

        `launch_persistent_context` 的 profile 在进程被强杀时经常丢 cookie，
        所以额外存一份 storage_state（600 权限）做兜底。
        """
        if self._context is None:
            return False
        try:
            state = self._context.storage_state()
        except Exception:  # noqa: BLE001 - 页面正在跳转时可能失败
            return False
        if not state or not state.get("cookies"):
            return False
        path = self._state_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            with contextlib.suppress(Exception):
                path.chmod(0o600)
        except Exception:  # noqa: BLE001
            return False
        self._log("登录态已保存到本地")
        return True

    def restore_state(self) -> bool:
        """启动时把上次保存的 cookie 注入当前上下文。"""
        if self._context is None:
            return False
        path = self._state_path()
        if not path.exists():
            return False
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return False
        cookies = state.get("cookies") or []
        if cookies:
            with contextlib.suppress(Exception):
                self._context.add_cookies(cookies)
                self._log("已恢复上次的登录态")
        return True

    def close(self) -> None:
        if self._context is not None:
            with contextlib.suppress(Exception):
                self.save_state()
            with contextlib.suppress(Exception):
                self._context.close()
            self._context = None
            self._page = None
        self._shutdown_playwright()

    def _shutdown_playwright(self) -> None:
        if self._playwright is not None:
            with contextlib.suppress(Exception):
                self._playwright.stop()
            self._playwright = None

    def __enter__(self) -> "BrowserSession":
        self.start()
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()


def launch_url_in_system_browser(url: str) -> None:
    """用系统默认浏览器打开链接（给「去浏览器登录」用）。"""
    import webbrowser

    webbrowser.open(url or PORTAL_BASE)
