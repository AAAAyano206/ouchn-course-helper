"""登录流程。

平台登录链：`passport.syxy.ouchn.cn/login?client_id=student&redirect_uri=.../student`
→ 统一登录页（页面可能带极验 v4 人机验证）
→ oauth2 authorize → 回跳 `student.syxy.ouchn.cn`（真正有直播课的那套系统）。

注意：早期用的是门户入口 `syxy-api/admin/oauth2/ssoLogin/webLogin`（client_id=admin），
登录后落在 manage 域，再跳转就会被平台判成「不合规操作，系统将自动关闭退出」。
学生端必须走 client_id=student 这条。

极验验证码只能由真人完成，所以本程序的做法是：
1. 用真实浏览器打开登录页；
2. 尽量帮用户把账号密码填好；
3. 把「过验证 + 点登录」留给用户；
4. 轮询检测登录是否成功，然后让浏览器把 cookie 留在本地 profile 里。
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Callable, Optional

from . import session_store
from .endpoints import LOGIN_HOSTS, PASSPORT_BASE, PORTAL_BASE, SESSION_ENTRY, STUDENT_LOGIN, is_login_url

log = logging.getLogger(__name__)

# 登录页上可能的账号 / 密码输入框选择器，按优先级排列（平台改版时往这里加）。
ACCOUNT_SELECTORS = (
    'input[name="username"]',
    'input[name="account"]',
    'input[name="loginName"]',
    'input[id*="user" i]',
    'input[placeholder*="账号"]',
    'input[placeholder*="学号"]',
    'input[placeholder*="用户名"]',
    'input[placeholder*="手机"]',
    'input[type="text"]',
)

PASSWORD_SELECTORS = (
    'input[type="password"]',
    'input[name="password"]',
    'input[placeholder*="密码"]',
)

SUBMIT_SELECTORS = (
    'button[type="submit"]',
    'button:has-text("登录")',
    'button:has-text("登 录")',
    '.login-btn',
    'input[type="submit"]',
)


@dataclass
class LoginState:
    logged_in: bool
    url: str = ""
    message: str = ""


def _first_visible(page, selectors, timeout_ms: int = 800) -> Optional[object]:
    """在若干选择器里找到第一个可见元素。"""
    for selector in selectors:
        try:
            locator = page.locator(selector).first
            locator.wait_for(state="visible", timeout=timeout_ms)
            return locator
        except Exception:  # noqa: BLE001 - 找不到就试下一个
            continue
    return None


def fill_credentials(page, account: str, password: str) -> bool:
    """尽力把账号密码填进登录表单；返回是否填了至少账号。"""
    if not account:
        return False
    account_box = _first_visible(page, ACCOUNT_SELECTORS)
    if account_box is None:
        log.info("没找到账号输入框，留给用户手动输入")
        return False
    account_box.fill(account)
    if password:
        password_box = _first_visible(page, PASSWORD_SELECTORS)
        if password_box is not None:
            password_box.fill(password)
    log.info("已自动填入账号（密码不会出现在日志里）")
    return True


def click_submit(page) -> bool:
    button = _first_visible(page, SUBMIT_SELECTORS, timeout_ms=500)
    if button is None:
        return False
    try:
        button.click()
        return True
    except Exception:  # noqa: BLE001
        return False


def is_logged_in(page, context=None) -> bool:
    """多信号判断是否已登录成功。"""
    try:
        url = page.url or ""
    except Exception:  # noqa: BLE001
        return False

    # 还在登录/授权页，一律不算（否则跳转过程中的 passport 页会被误判）
    if is_login_url(url):
        return False

    # 信号 1：本地有平台签发的 token cookie（只看 ouchn 域，避免被别的站点误伤）
    try:
        cookies = context.cookies() if context is not None else page.context.cookies()
        for cookie in cookies:
            domain = (cookie.get("domain") or "").lower()
            if "ouchn" not in domain:
                continue
            if cookie.get("name") in ("token", "access_token", "refresh_token"):
                if cookie.get("value"):
                    return True
    except Exception:  # noqa: BLE001
        pass

    # 信号 2：页面上出现登录后才有的入口
    try:
        if page.locator("text=退出登录").count() > 0:
            return True
    except Exception:  # noqa: BLE001
        pass

    # 信号 3：进了只有登录后才会去的业务页（管理端/学习空间）
    if "manage.syxy.ouchn.cn" in url:
        return True
    try:
        if "lms.ouchn.cn" in url and "login" not in url:
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def wait_for_login(
    page,
    context=None,
    timeout: int = 300,
    poll_interval: float = 1.5,
    on_tick: Optional[Callable[[int], None]] = None,
) -> LoginState:
    """等用户完成登录。返回结果，不抛异常（超时算失败）。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_logged_in(page, context):
            try:
                url = page.url
            except Exception:  # noqa: BLE001
                url = ""
            return LoginState(True, url, "登录成功")
        if on_tick is not None:
            on_tick(int(deadline - time.time()))
        time.sleep(poll_interval)
    return LoginState(False, getattr(page, "url", ""), "等待登录超时")


def open_login_page(session, on_log: Optional[Callable[[str], None]] = None) -> object:
    """打开登录入口，返回页面对象。"""
    log_fn = on_log or (lambda _m: None)
    page = session.page()
    log_fn("正在打开统一登录页…")
    page.goto(STUDENT_LOGIN, wait_until="domcontentloaded", timeout=60000)
    # 等 SPA 渲染出表单
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:  # noqa: BLE001
        pass
    log_fn("登录页已打开，请在浏览器窗口里完成验证")
    return page


def login_with_form(
    session,
    account: str,
    password: str,
    on_log: Optional[Callable[[str], None]] = None,
    timeout: int = 300,
    auto_click: bool = False,
) -> LoginState:
    """程序内登录：只把账号密码填好，**不自动提交**，点「登录」由用户完成。

    平台对「自动提交登录」比较敏感（出现过「不合规操作」风控提示），
    所以默认把最后一步交回给用户，只帮他省掉打字。
    """
    log_fn = on_log or (lambda _m: None)
    page = open_login_page(session, log_fn)
    if account:
        fill_credentials(page, account, password)
        log_fn("账号已填入")
        if auto_click:
            clicked = click_submit(page)
            if clicked:
                log_fn("已自动点击「登录」；如果出现滑块或错误提示，请手动处理")
            else:
                log_fn("没找到登录按钮，请手动点击")
        else:
            log_fn("账号密码已填好，请你在浏览器窗口里点「登录」并完成验证码")
    else:
        log_fn("请手动输入账号密码并登录")
    state = wait_for_login(page, session.context, timeout=timeout)
    if state.logged_in:
        session_store.persist_from_session(session, account)
        session.save_state()
    log_fn(state.message)
    return state


def login_manual(
    session,
    on_log: Optional[Callable[[str], None]] = None,
    timeout: int = 300,
) -> LoginState:
    """浏览器登录：只打开页面，全部交给用户。"""
    log_fn = on_log or (lambda _m: None)
    page = open_login_page(session, log_fn)
    log_fn("请在这个浏览器窗口里手动登录（账号密码、滑块都由你来）")
    state = wait_for_login(page, session.context, timeout=timeout)
    if state.logged_in:
        session_store.persist_from_session(session)
        session.save_state()
    log_fn(state.message)
    return state


def probe_login(session) -> bool:
    """打开门户首页判断当前 profile 是否还带着有效登录态。"""
    page = session.open(PORTAL_BASE)
    try:
        page.wait_for_load_state("domcontentloaded", timeout=30000)
    except Exception:  # noqa: BLE001
        pass
    return is_logged_in(page, session.context)
