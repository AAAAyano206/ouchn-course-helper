"""B 方案（半自动连播）的单元测试。

全部用假的 API 和假的 open_fn，不联网、不开浏览器。
"""

from ouchn_helper import player
from ouchn_helper.api import APIError


class FakeLesson:
    def __init__(self, lid, name, finished=False, can_enter_live=False, can_playback=False):
        self.live_lessons_id = lid
        self.course_name = name
        self.lesson_name = "第1次直播课"
        self.finished = finished
        self.can_enter_live = can_enter_live
        self.can_playback = can_playback


class FakeAPI:
    def __init__(self, lessons, live=None, playback=None):
        self._lessons = lessons
        self._live = live or {}
        self._playback = playback or {}
        self.live_lesson_calls = 0

    def live_lessons(self):
        self.live_lesson_calls += 1
        return self._lessons

    def live_url(self, lesson_id):
        if lesson_id in self._live:
            return self._live[lesson_id]
        raise APIError("当前时间不可进入该直播")

    def playback_url(self, lesson_id):
        if lesson_id in self._playback:
            return self._playback[lesson_id]
        raise APIError("直播尚未结束，暂不可观看回放")


def test_resolve_url_prefers_live_when_enterable():
    lesson = FakeLesson("a", "语文", can_enter_live=True)
    api = FakeAPI([lesson], live={"a": "https://live.example/a"}, playback={"a": "https://pb.example/a"})
    assert player.resolve_url(api, lesson) == ("https://live.example/a", "直播")


def test_resolve_url_falls_back_to_playback():
    lesson = FakeLesson("b", "数学", can_enter_live=False)
    api = FakeAPI([lesson], playback={"b": "https://pb.example/b"})
    assert player.resolve_url(api, lesson) == ("https://pb.example/b", "回放")


def test_resolve_url_raises_when_both_fail():
    lesson = FakeLesson("c", "英语", can_enter_live=True)
    api = FakeAPI([lesson])
    try:
        player.resolve_url(api, lesson)
    except APIError as exc:
        assert "回放" in str(exc)
    else:  # pragma: no cover - 失败时走到这里说明逻辑错了
        raise AssertionError("两边都拿不到地址时应该抛 APIError")


def test_autoplay_dry_run_does_not_open_browser():
    lessons = [FakeLesson("a", "语文", can_enter_live=True), FakeLesson("b", "数学", finished=True)]
    api = FakeAPI(lessons, live={"a": "https://live.example/a"})
    opened = []
    result = player.autoplay(api, open_fn=lambda url: opened.append(url) or True, dry_run=True)
    assert opened == []
    assert result.opened == ["语文 · 第1次直播课"]


def test_autoplay_skips_finished_and_records_error():
    lessons = [FakeLesson("a", "语文", finished=True), FakeLesson("b", "数学", can_enter_live=False)]
    api = FakeAPI(lessons)
    result = player.autoplay(api, open_fn=lambda url: True)
    assert result.opened == []
    assert len(result.errors) == 1
    assert "数学" in result.errors[0]


def test_autoplay_moves_on_after_completion():
    lesson = FakeLesson("a", "语文", can_enter_live=True)
    api = FakeAPI([lesson], live={"a": "https://live.example/a"})
    opened = []

    def opener(url):
        opened.append(url)
        # 打开即视为完成：下一次轮询应该看到 finished
        lesson.finished = True
        return True

    result = player.autoplay(api, open_fn=opener, poll_seconds=0.01, max_wait_minutes=1)
    assert opened == ["https://live.example/a"]
    assert result.finished == ["语文"]


def test_autoplay_respects_should_stop():
    lesson = FakeLesson("a", "语文", can_enter_live=True)
    api = FakeAPI([lesson], live={"a": "https://live.example/a"})
    result = player.autoplay(api, open_fn=lambda url: True, should_stop=lambda: True)
    assert result.stopped is True
    assert result.opened == []
