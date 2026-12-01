"""进度汇总与报告导出。纯逻辑，不碰浏览器，方便测试。"""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional

from .portal import Course, CourseSnapshot


@dataclass
class Summary:
    total: int = 0
    with_progress: int = 0
    finished: int = 0
    unfinished: int = 0
    average: Optional[float] = None
    generated_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))

    def as_text(self) -> str:
        if self.total == 0:
            return "没有课程数据。"
        head = "共 %d 门课：已完成 %d，未完成 %d" % (self.total, self.finished, self.unfinished)
        if self.with_progress:
            head += "，平均进度 %.1f%%" % (self.average or 0.0)
        return head


def summarize(courses: Iterable[Course]) -> Summary:
    courses = list(courses)
    if not courses:
        return Summary()
    values = [c.progress for c in courses if c.progress is not None]
    done = sum(1 for c in courses if c.finished)
    return Summary(
        total=len(courses),
        with_progress=len(values),
        finished=done,
        unfinished=len(courses) - done,
        average=(sum(values) / len(values)) if values else None,
    )


def format_report(snapshot: CourseSnapshot) -> str:
    """输出一段给人看的文本报告（GUI 日志 / 控制台共用）。"""
    lines: List[str] = []
    if snapshot.error:
        lines.append(snapshot.error)
    if not snapshot.courses:
        lines.append("没有可展示的课程。")
        return "\n".join(lines)

    lines.append(summarize(snapshot.courses).as_text())
    lines.append("")
    lines.append("%-3s %-38s %s" % ("#", "课程", "进度"))
    lines.append("-" * 60)
    for index, course in enumerate(snapshot.courses, 1):
        title = course.title if len(course.title) <= 36 else course.title[:35] + "…"
        lines.append("%-3d %-38s %s" % (index, title, course.percent_text()))
    if snapshot.checked_url:
        lines.append("")
        lines.append("数据来源：%s" % snapshot.checked_url)
    return "\n".join(lines)


def _safe_filename(name: str) -> str:
    return "".join(ch if ch not in '\\/:*?"<>|' else "_" for ch in name)


def export_csv(snapshot: CourseSnapshot, directory: Optional[Path] = None) -> Path:
    """导出 CSV，返回文件路径。"""
    directory = Path(directory) if directory else Path.cwd()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / ("course-progress-%s.csv" % time.strftime("%Y%m%d-%H%M%S"))
    with target.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["课程名称", "状态", "观看时长", "完成百分比", "链接", "备注"])
        for course in snapshot.courses:
            writer.writerow(
                [
                    course.title,
                    course.status or course.percent_text(),
                    course.watch,
                    "" if course.progress is None else course.progress,
                    course.url,
                    course.detail,
                ]
            )
    return target


def export_markdown(snapshot: CourseSnapshot, directory: Optional[Path] = None) -> Path:
    directory = Path(directory) if directory else Path.cwd()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / ("course-progress-%s.md" % time.strftime("%Y%m%d-%H%M%S"))
    lines = ["# 网课进度报告", "", "生成时间：%s" % time.strftime("%Y-%m-%d %H:%M:%S"), ""]
    lines.append(summarize(snapshot.courses).as_text())
    lines.append("")
    lines.append("| 课程 | 进度 |")
    lines.append("| --- | --- |")
    for course in snapshot.courses:
        lines.append("| %s | %s |" % (course.title.replace("|", "\\|"), course.percent_text()))
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def export_any(snapshot: CourseSnapshot, fmt: str = "csv", directory: Optional[Path] = None) -> Path:
    fmt = (fmt or "csv").lower()
    if fmt == "md":
        return export_markdown(snapshot, directory)
    return export_csv(snapshot, directory)
