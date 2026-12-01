"""用假对象测试课程卡片解析，不依赖真实浏览器。"""

from ouchn_helper.portal import Course, _dedupe, _extract_progress, parse_course_cards


class FakeLocator:
    def __init__(self, items):
        self._items = items

    def count(self):
        return len(self._items)

    def nth(self, index):
        return self._items[index]

    @property
    def first(self):
        return self._items[0] if self._items else self

    def inner_text(self):
        return ""

    def get_attribute(self, name):
        return ""


class FakeCard:
    def __init__(self, text, href=""):
        self.text = text
        self.href = href
        self._link = FakeLink(href) if href else FakeLocator([])

    def inner_text(self):
        return self.text

    def locator(self, selector):
        if selector == "a":
            return self._link
        return FakeLocator([])


class FakeLink:
    def __init__(self, href):
        self.href = href

    def count(self):
        return 1

    @property
    def first(self):
        return self

    def get_attribute(self, name):
        return self.href if name == "href" else ""


class FakePage:
    def __init__(self, cards):
        self._cards = cards

    def locator(self, selector):
        if selector == ".course-item":
            return FakeLocator(self._cards)
        return FakeLocator([])


def test_extract_progress():
    assert _extract_progress("进度 42%") == 42.0
    assert _extract_progress("100%") == 100.0
    assert _extract_progress("还没有进度") is None


def test_parse_course_cards():
    page = FakePage([
        FakeCard("管理学基础\n进度 100%", "/course/1"),
        FakeCard("计算机应用基础\n进度 42.5%", "/course/2"),
    ])
    courses = parse_course_cards(page, "https://lms.ouchn.cn")
    assert len(courses) == 2
    assert courses[0].title == "管理学基础"
    assert courses[0].progress == 100.0
    assert courses[0].url == "https://lms.ouchn.cn/course/1"


def test_parse_course_cards_empty():
    assert parse_course_cards(FakePage([]), "") == []


def test_dedupe_keeps_order():
    courses = [Course(title="A"), Course(title="B"), Course(title="A")]
    assert [c.title for c in _dedupe(courses)] == ["A", "B"]
