"""课程信息抓取。

平台是 SPA，DOM 结构会随改版变化。这里的策略是：
1. 先试一批已知候选地址，哪个能拿到课程页就用哪个；
2. 解析时用「多组选择器 + 文本启发式」兜底；
3. 解析不出来就把整页 HTML 存到 dump 目录，方便后续修选择器。

v0.1.0 不保证对每一种课程页结构都精准，但保证不会静默失败——
拿不到数据时会明确告诉用户去哪里找 dump。
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

from . import config, session_store
from .api import APIError
from .endpoints import LMS_BASE, LMS_LOGIN, PORTAL_BASE, STUDENT_SPACE

log = logging.getLogger(__name__)

# 登录后可能能打开出课程列表的地址，按顺序尝试。
CANDIDATE_COURSE_URLS = (
    LMS_BASE + "/lms/",
    LMS_BASE + "/lms/course",
    STUDENT_SPACE,
    PORTAL_BASE + "/template/myCourse/index.html",
    PORTAL_BASE + "/template/study/index.html",
)

# 课程卡片可能的选择器
COURSE_CARD_SELECTORS = (
    ".course-item",
    ".course-card",
    ".course-list-item",
    "[class*='courseCard']",
    "[class*='course-item']",
    "li[class*='course']",
    ".el-card",
)

PERCENT_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)\s*%")


@dataclass
class Course:
    """一门课。"""

    title: str
    url: str = ""
    progress: Optional[float] = None  # 0-100
    detail: str = ""
    source: str = ""
    status: str = ""  # 平台给出的完成状态，如「未完成」「已完成」
    watch: str = ""  # 观看时长，如「0分钟」

    def percent_text(self) -> str:
        if self.status:
            return self.status
        if self.progress is None:
            return "未知"
        return "%.0f%%" % self.progress

    @property
    def finished(self) -> bool:
        if self.progress is not None and self.progress >= 100:
            return True
        text = (self.status or "") + (self.watch or "")
        return "已完成" in text or "已看完" in text


@dataclass
class CourseSnapshot:
    """一次抓取的完整结果。"""

    courses: List[Course] = field(default_factory=list)
    checked_url: str = ""
    dump_path: str = ""
    error: str = ""

    @property
    def ok(self) -> bool:
        return bool(self.courses)


def _text_of(element, selector: str) -> str:
    try:
        locator = element.locator(selector).first
        if locator.count() == 0:
            return ""
        return (locator.inner_text() or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _extract_progress(text: str) -> Optional[float]:
    match = PERCENT_RE.search(text or "")
    if not match:
        return None
    try:
        value = float(match.group(1))
    except ValueError:
        return None
    return max(0.0, min(100.0, value))


def parse_course_cards(html_or_page, base_url: str = "") -> List[Course]:
    """从一个 Playwright page 对象里解析课程卡片。

    故意做成对 page 的鸭子类型访问，方便测试时传假对象。
    """
    courses: List[Course] = []
    for selector in COURSE_CARD_SELECTORS:
        try:
            count = html_or_page.locator(selector).count()
        except Exception:  # noqa: BLE001
            continue
        if count == 0:
            continue
        for index in range(min(count, 60)):
            try:
                element = html_or_page.locator(selector).nth(index)
                text = (element.inner_text() or "").strip()
            except Exception:  # noqa: BLE001
                continue
            if not text:
                continue
            title = text.splitlines()[0].strip()
            if len(title) < 2:
                continue
            url = ""
            try:
                link = element.locator("a").first
                if link.count() > 0:
                    url = link.get_attribute("href") or ""
            except Exception:  # noqa: BLE001
                url = ""
            if url and url.startswith("/") and base_url:
                url = base_url.rstrip("/") + url
            courses.append(
                Course(
                    title=title,
                    url=url,
                    progress=_extract_progress(text),
                    detail=text.replace("\n", " | ")[:180],
                    source=selector,
                )
            )
        if courses:
            break
    return _dedupe(courses)


def _dedupe(courses: List[Course]) -> List[Course]:
    seen = set()
    result = []
    for course in courses:
        key = course.title.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(course)
    return result


def dump_page(page, name: str) -> str:
    """把当前页面 HTML 存到 dump 目录，返回路径。"""
    target = config.dump_dir() / ("%s-%s.html" % (name, time.strftime("%Y%m%d-%H%M%S")))
    try:
        target.write_text(page.content(), encoding="utf-8")
        log.info("已保存页面结构：%s", target)
        return str(target)
    except Exception as exc:  # noqa: BLE001
        log.warning("保存页面失败：%s", exc)
        return ""


def fetch_courses_via_api(token: str, on_log: Optional[Callable[[str], None]] = None) -> List[Course]:
    """用 token 调学生空间接口，把直播课转成 Course 列表。"""
    log_fn = on_log or (lambda _m: None)
    from .api import OuchnAPI  # 延迟导入，避免无网络依赖时导入失败

    api = OuchnAPI(token)
    lessons = api.live_lessons()
    log_fn("接口返回 %d 节直播课" % len(lessons))
    courses: List[Course] = []
    for lesson in lessons:
        detail_bits = [lesson.lesson_name, lesson.teacher, lesson.start_time]
        courses.append(
            Course(
                title=lesson.course_name or lesson.live_class_name,
                url="",
                progress=None,
                detail=" · ".join([b for b in detail_bits if b]),
                source="直播课",
                status=lesson.completion_status,
                watch=lesson.completion_degree,
            )
        )
    return courses


def fetch_courses_via_api_placeholder() -> None:
    """占位，保持函数顺序稳定。"""


def fetch_courses(  # noqa: PLR0913
    session=None,
    token: str = "",
    on_log: Optional[Callable[[str], None]] = None,
    dump_html: bool = True,
) -> CourseSnapshot:
    """优先用接口读直播课；拿不到再退回页面解析。"""
    log_fn = on_log or (lambda _m: None)
    token = token or session_store.load_token()
    if token:
        try:
            courses = fetch_courses_via_api(token, on_log=log_fn)
            log_fn("接口读取成功：%d 节课（直播课）" % len(courses))
            return CourseSnapshot(courses=courses, checked_url="api:liveLessons")
        except APIError as exc:
            log_fn("接口读取失败：%s" % exc)
    else:
        log_fn("本地还没有登录态，先登录一次")
    if session is None:
        return CourseSnapshot(error="没有可用登录态，请先点「登录」")

    last_error = ""
    for url in CANDIDATE_COURSE_URLS:
        try:
            log_fn("尝试打开：%s" % url)
            page = session.page()
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=12000)
            except Exception:  # noqa: BLE001
                pass
            current = page.url or url
            courses = parse_course_cards(page, current)
            if courses:
                log_fn("在 %s 找到 %d 门课" % (current, len(courses)))
                return CourseSnapshot(courses=courses, checked_url=current)
            log_fn("这个地址没解析出课程，换下一个")
        except Exception as exc:  # noqa: BLE001
            last_error = "%s: %s" % (url, exc)
            log_fn("打不开 %s（%s）" % (url, exc.__class__.__name__))
            continue

    # 全军覆没：把门户和学习网首页都存下来，方便排查
    dump_path = ""
    if dump_html:
        try:
            page = session.open(PORTAL_BASE)
            dump_path = dump_page(page, "portal-home")
        except Exception:  # noqa: BLE001
            pass
    message = "没有从候选页面里解析出课程。"
    if last_error:
        message += " 最后一次错误：%s" % last_error
    if dump_path:
        message += " 已把页面结构存到 %s，把这个文件发给开发者就能补上解析规则。" % dump_path
    log_fn(message)
    return CourseSnapshot(checked_url="", dump_path=dump_path, error=message)
