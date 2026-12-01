"""国家开放大学实验学院「学生空间」的后端接口客户端。

为什么不用页面抓取：学生空间前端内置 `disable-devtool`，一旦检测到开发者
工具（包括 Playwright 的 CDP 连接）就会 `document.write` 把整个页面重写成
「不合规操作，系统将自动关闭退出！」。页面因此不可读，但**后端接口本身
是正常的**，只要请求带上 `Authorization: Bearer <token>`。

token 来自登录后的 cookie，登录一次可复用 7 天左右。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any

BASE = "https://student.syxy.ouchn.cn"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
)


class APIError(RuntimeError):
    """接口返回了非 0 的业务码，或网络层失败。"""


@dataclass
class LiveLesson:
    """一节直播课（含回放）。"""

    course_id: str
    course_name: str
    live_class_name: str
    lesson_name: str
    teacher: str
    start_time: str
    end_time: str
    completion_status: str
    completion_degree: str
    watch_duration: str
    vod_duration: str
    can_enter_live: bool
    can_playback: bool
    live_lessons_id: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> "LiveLesson":
        return cls(
            course_id=str(item.get("courseId") or ""),
            course_name=item.get("courseName") or "",
            live_class_name=item.get("liveClassName") or "",
            lesson_name=item.get("liveLessonName") or "",
            teacher=item.get("teacherName") or "",
            start_time=item.get("startTime") or "",
            end_time=item.get("endTime") or "",
            completion_status=item.get("completionStatus") or "",
            completion_degree=item.get("completionDegree") or "",
            watch_duration=str(item.get("watchDuration") or ""),
            vod_duration=str(item.get("vodDuration") or ""),
            can_enter_live=bool(item.get("canEnterLive")),
            can_playback=bool(item.get("canPlayback")),
            live_lessons_id=item.get("liveClassLessonsId") or "",
            raw=item,
        )

    @property
    def finished(self) -> bool:
        if "已完成" in (self.completion_status or ""):
            return True
        if "已看完" in (self.watch_duration or ""):
            return True
        degree = (self.completion_degree or "").strip()
        if degree.endswith("分钟") or degree.endswith("分"):
            return degree.startswith("100")
        return degree in {"100%", "100", "已完成"}


@dataclass
class SchoolRoll:
    student_number: str
    name: str
    semester_name: str
    current_semester_name: str
    specialty_name: str
    specialty_level: str
    student_type: str
    school_name: str
    status_name: str


class OuchnAPI:
    """带 token 的学生空间接口客户端。"""

    def __init__(self, token: str, base: str = BASE, timeout: float = 25.0):
        if not token:
            raise APIError("缺少 token，请先登录")
        self.token = token
        self.base = base.rstrip("/")
        self.timeout = timeout

    # ---- 底层 ----
    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = self.base + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            url += "?" + urllib.parse.urlencode(clean)
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": "Bearer " + self.token,
                "Accept": "application/json, text/plain, */*",
                "User-Agent": USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                payload = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            message = ""
            try:
                message = (json.loads(body) or {}).get("msg") or ""
            except ValueError:
                message = ""
            if message:
                raise APIError("接口 %s：%s" % (path, message)) from exc
            raise APIError("接口 %s 返回 HTTP %s：%s" % (path, exc.code, body[:200])) from exc
        except urllib.error.URLError as exc:
            raise APIError("连不上学生空间：%s" % (exc.reason,)) from exc
        try:
            data = json.loads(payload)
        except ValueError as exc:
            raise APIError("接口 %s 返回的不是 JSON：%s" % (path, payload[:160])) from exc
        if data.get("code") != 0:
            raise APIError("接口 %s 报错：%s" % (path, data.get("msg") or data))
        return data.get("data")

    # ---- 业务 ----
    def user_info(self) -> dict[str, Any]:
        return self.get("/api/admin/user/info") or {}

    def school_rolls(self) -> list[SchoolRoll]:
        data = self.get("/api/student/schoolRoll/user/schoolRolls") or {}
        out = []
        for item in data.get("schoolRolls") or []:
            out.append(
                SchoolRoll(
                    student_number=item.get("studentNumber") or "",
                    name=item.get("name") or "",
                    semester_name=item.get("semesterName") or "",
                    current_semester_name=item.get("currentSemesterName") or "",
                    specialty_name=item.get("specialtyName") or "",
                    specialty_level=item.get("specialtyLevelName") or "",
                    student_type=item.get("studentTypeName") or "",
                    school_name=item.get("teachingSchoolName") or item.get("provinceSchoolName") or "",
                    status_name=item.get("statusName") or "",
                )
            )
        return out

    def live_lessons(self, page_size: int = 100, max_pages: int = 30) -> list[LiveLesson]:
        """分页拉取全部直播课。"""
        out: list[LiveLesson] = []
        page = 1
        while page <= max_pages:
            data = self.get(
                "/api/teaching/liveClassStudents/studentSpace/liveLessons/page",
                {"liveSearchType": 1, "current": page, "size": page_size},
            ) or {}
            records = data.get("records") or []
            for r in records:
                out.append(LiveLesson.from_payload(r))
            total = int(data.get("total") or 0)
            if not records or len(out) >= total or len(records) < page_size:
                break
            page += 1
        return out

    def live_url(self, lesson_id: str) -> str:
        """取这节课的直播地址（保利威等第三方直播间的直链）。"""
        data = self.get(
            "/api/teaching/liveClassStudents/studentSpace/liveLessons/%s/liveUrl" % lesson_id
        )
        if not isinstance(data, str) or not data:
            raise APIError("没有拿到直播地址")
        return data

    def playback_url(self, lesson_id: str) -> str:
        """取这节课的回放地址；直播还没结束时平台会拒绝。"""
        data = self.get(
            "/api/teaching/liveClassStudents/studentSpace/liveLessons/%s/playbackUrl"
            % lesson_id
        )
        if not isinstance(data, str) or not data:
            raise APIError("没有拿到回放地址")
        return data
