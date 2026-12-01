"""API 客户端的离线测试：不访问网络，只验证请求构造与响应解析。"""

import json
import urllib.request

import pytest

from ouchn_helper.api import APIError, LiveLesson, OuchnAPI


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self):
        return json.dumps(self._payload, ensure_ascii=False).encode("utf-8")


def test_get_sends_bearer_token(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout=None):
        seen["url"] = request.full_url
        seen["auth"] = request.get_header("Authorization")
        return FakeResponse({"code": 0, "data": {"name": "周雨"}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    data = OuchnAPI("abc123").get("/api/admin/user/info")
    assert data == {"name": "周雨"}
    assert seen["auth"] == "Bearer abc123"
    assert seen["url"].startswith("https://student.syxy.ouchn.cn/api/admin/user/info")


def test_get_raises_on_business_error(monkeypatch):
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse({"code": 401, "msg": "登录已过期", "data": None}),
    )
    with pytest.raises(APIError) as excinfo:
        OuchnAPI("expired").get("/api/admin/menu")
    assert "登录已过期" in str(excinfo.value)


def test_live_lessons_follows_pagination(monkeypatch):
    pages = {
        1: {"code": 0, "data": {"records": [{"liveLessonsId": 1, "courseName": "A", "completionStatus": "未完成"}], "current": 1, "size": 1, "total": 2}},
        2: {"code": 0, "data": {"records": [{"liveLessonsId": 2, "courseName": "B", "completionStatus": "已完成"}], "current": 2, "size": 1, "total": 2}},
    }

    def fake_urlopen(request, timeout=None):
        page = int(request.full_url.split("current=")[1].split("&")[0])
        return FakeResponse(pages[page])

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    lessons = OuchnAPI("abc").live_lessons(page_size=1)
    assert [lesson.course_name for lesson in lessons] == ["A", "B"]
    assert lessons[1].finished is True
    assert lessons[0].finished is False


def test_live_lesson_finished_accepts_watched_text():
    lesson = LiveLesson.from_payload({"courseName": "X", "completionStatus": "未完成", "watchDuration": "100", "vodDuration": "100"})
    assert lesson.finished is False
    done = LiveLesson.from_payload({"courseName": "Y", "completionStatus": "未完成", "watchDuration": "已看完"})
    assert done.finished is True
