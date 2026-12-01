"""B 方案：半自动播放辅助。

它只做三件事，而且都摆在明面上：

1. 从学生空间接口取这节课的**直播地址**或**回放地址**；
2. 用系统默认浏览器把它打开（不需要控制浏览器，也就不会触发前端的防调试检测）；
3. 轮询接口，发现这节看完了，就自动打开下一节。

它**不**伪造观看时长、**不**绕过验证码、**不**代替你听课。平台认不认「有效观看」
由平台自己判定，本工具只负责省掉「找下一节、复制链接」这些重复动作。
"""

from __future__ import annotations

import time
import webbrowser
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from .api import APIError, LiveLesson, OuchnAPI

log = None  # 兼容旧引用；真正的日志走 on_log 回调


@dataclass
class PlayResult:
    """一轮连播的结果。"""

    opened: List[str] = field(default_factory=list)
    finished: List[str] = field(default_factory=list)
    skipped: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    stopped: bool = False


def resolve_url(api: OuchnAPI, lesson: LiveLesson, prefer_playback: bool = False) -> tuple[str, str]:
    """拿到这节可打开的地址，返回 (url, "直播" | "回放")。"""
    if not prefer_playback and lesson.can_enter_live:
        try:
            return api.live_url(lesson.live_lessons_id), "直播"
        except APIError:
            pass
    try:
        return api.playback_url(lesson.live_lessons_id), "回放"
    except APIError as exc:
        raise APIError(
            "这节还没有回放（%s）。直播结束后大约半小时才会生成回放，"
            "也可以等直播开始时点「进入直播」。" % exc
        ) from exc


def autoplay(
    api: OuchnAPI,
    lessons: Optional[List[LiveLesson]] = None,
    on_log: Optional[Callable[[str], None]] = None,
    open_fn: Optional[Callable[[str], bool]] = None,
    poll_seconds: float = 60,
    max_wait_minutes: int = 200,
    should_stop: Optional[Callable[[], bool]] = None,
    dry_run: bool = False,
) -> PlayResult:
    """依次打开未完成的课；一节完成就自动开下一节。

    lessons 为空时自己拉一遍。open_fn 默认用 webbrowser.open（系统浏览器），
    这样不需要 Playwright 控制页面，也不会被前端防调试机制盯上。
    """
    log_fn = on_log or (lambda _m: None)
    opener = open_fn or webbrowser.open
    result = PlayResult()

    if lessons is None:
        log_fn("正在读取课程列表…")
        lessons = api.live_lessons()

    pending = [l for l in lessons if not l.finished]
    if not pending:
        log_fn("所有课程都已完成，没有要播的")
        return result

    log_fn("待播 %d 节，每节最多等 %d 分钟" % (len(pending), max_wait_minutes))

    for index, lesson in enumerate(pending):
        if should_stop and should_stop():
            result.stopped = True
            log_fn("已被停止")
            return result

        try:
            url, kind = resolve_url(api, lesson)
        except APIError as exc:
            result.errors.append("%s：%s" % (lesson.course_name, exc))
            log_fn("跳过「%s」：%s" % (lesson.course_name, exc))
            continue

        title = "%s · %s" % (lesson.course_name, lesson.lesson_name)
        log_fn("第 %d/%d 节：%s（%s）" % (index + 1, len(pending), title, kind))
        result.opened.append(title)

        if dry_run:
            log_fn("（演练模式，不打开浏览器）")
            continue

        try:
            opened = opener(url)
        except Exception as exc:  # noqa: BLE001 - 打开浏览器失败不该中断整轮
            result.errors.append("%s：打开浏览器失败 %s" % (lesson.course_name, exc))
            log_fn("打开失败：%s" % exc)
            continue
        if not opened:
            result.errors.append("%s：系统没能打开浏览器" % lesson.course_name)
            log_fn("系统没能打开浏览器，跳过")
            continue

        log_fn("已在浏览器打开。等它变成「已完成」…")

        deadline = time.time() + max_wait_minutes * 60
        while time.time() < deadline:
            if should_stop and should_stop():
                result.stopped = True
                log_fn("已被停止")
                return result
            time.sleep(max(1.0, float(poll_seconds)))
            try:
                fresh = {l.live_lessons_id: l for l in api.live_lessons()}
            except APIError as exc:
                log_fn("刷新状态失败：%s" % exc)
                continue
            latest = fresh.get(lesson.live_lessons_id)
            if latest and latest.finished:
                result.finished.append(lesson.course_name)
                log_fn("「%s」已完成，进入下一节" % lesson.course_name)
                break
        else:
            result.skipped.append(lesson.course_name)
            log_fn("「%s」等了 %d 分钟还没完成，跳过" % (lesson.course_name, max_wait_minutes))

    log_fn(
        "连播结束：打开 %d 节，完成 %d 节，跳过 %d 节，出错 %d 条"
        % (len(result.opened), len(result.finished), len(result.skipped), len(result.errors))
    )
    return result
