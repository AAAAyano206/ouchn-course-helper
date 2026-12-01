from pathlib import Path

from ouchn_helper.portal import Course, CourseSnapshot
from ouchn_helper.progress import export_csv, export_markdown, format_report, summarize


def make_courses():
    return [
        Course(title="管理学基础", progress=100.0),
        Course(title="计算机应用基础", progress=42.5),
        Course(title="思想道德与法治", progress=None),
    ]


def test_summarize():
    summary = summarize(make_courses())
    assert summary.total == 3
    assert summary.with_progress == 2
    assert summary.finished == 1
    assert summary.average is not None
    assert abs(summary.average - 71.25) < 0.01


def test_summarize_empty():
    summary = summarize([])
    assert summary.total == 0
    assert summary.average is None


def test_format_report_mentions_courses():
    snapshot = CourseSnapshot(courses=make_courses(), checked_url="https://example.test/course")
    text = format_report(snapshot)
    assert "管理学基础" in text
    assert "100%" in text
    assert "未知" in text
    assert "https://example.test/course" in text


def test_format_report_with_error():
    snapshot = CourseSnapshot(error="解析失败")
    assert "解析失败" in format_report(snapshot)


def test_export_csv(tmp_path: Path):
    snapshot = CourseSnapshot(courses=make_courses())
    target = export_csv(snapshot, tmp_path)
    assert target.exists()
    content = target.read_text(encoding="utf-8-sig")
    assert "课程名称" in content
    assert "管理学基础" in content


def test_export_markdown(tmp_path: Path):
    snapshot = CourseSnapshot(courses=make_courses())
    target = export_markdown(snapshot, tmp_path)
    assert target.exists()
    content = target.read_text(encoding="utf-8")
    assert "| 课程 | 进度 |" in content
    assert "计算机应用基础" in content
