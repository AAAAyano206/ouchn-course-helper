"""自动播放辅助（v0.2.0 的骨架）。

它做的事情很有限，也很诚实：
- 打开一门课的页面；
- 尝试点「下一页 / 继续学习」，把章节串起来；
- 遇到播放器、弹题、验证码时停下，在日志里提示用户接手。

它**不**伪造观看进度，也**不**绕过平台的检测机制。
平台是否认定「有效观看」由平台决定，本工具只负责省掉重复点击。
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

log = logging.getLogger(__name__)

# 常见的「继续 / 下一节」按钮文案
NEXT_BUTTON_TEXTS = ("下一节", "下一章", "继续学习", "继续观看", "下一个", "下一讲")


@dataclass
class PlayResult:
    advanced: int = 0
    stopped: bool = True
    reason: str = ""
    visited: List[str] = field(default_factory=list)


def _click_next(page) -> bool:
    for text in NEXT_BUTTON_TEXTS:
        try:
            locator = page.get_by_text(text, exact=False).first
            if locator.count() == 0:
                continue
            locator.click(timeout=2500)
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


def _looks_like_blocker(page) -> str:
    """检测页面上是否有需要人接手的元素。"""
    try:
        content = (page.content() or "")[:200000]
    except Exception:  # noqa: BLE001
        return ""
    markers = {
        "验证码": "出现验证码",
        "滑块": "出现滑块验证",
        "人脸识别": "要求人脸识别",
        "请回答问题": "出现课堂弹题",
        "拖动下方滑块": "出现滑块验证",
    }
    for marker, reason in markers.items():
        if marker in content:
            return reason
    return ""


def autoplay(
    session,
    start_url: str,
    max_steps: int = 50,
    seconds_between: int = 8,
    on_log: Optional[Callable[[str], None]] = None,
    dry_run: bool = False,
) -> PlayResult:
    """从 start_url 开始，串行推进章节。"""
    log_fn = on_log or (lambda _m: None)
    result = PlayResult()
    if not start_url:
        result.reason = "没有可用的课程链接"
        log_fn(result.reason)
        return result

    try:
        page = session.open(start_url)
    except Exception as exc:  # noqa: BLE001
        result.reason = "打不开课程页：%s" % exc
        log_fn(result.reason)
        return result

    for step in range(max_steps):
        blocker = _looks_like_blocker(page)
        if blocker:
            result.reason = blocker + "，需要你手动处理"
            log_fn(result.reason)
            return result

        result.visited.append(page.url)
        log_fn("第 %d 步：%s" % (step + 1, page.url))

        if dry_run:
            result.reason = "演练模式，不点击"
            return result

        if not _click_next(page):
            result.reason = "找不到「下一节」按钮，可能已经是最后一节"
            log_fn(result.reason)
            return result

        result.advanced += 1
        time.sleep(max(1, seconds_between))

    result.reason = "达到最大步数限制"
    return result
