"""生成一张 GUI 预览图，用于 README / 文档（不联网、不含任何真实凭证）。"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("OUCHN_HELPER_HOME", "/tmp/ouchn-gui-shot")

from ouchn_helper import portal  # noqa: E402
from ouchn_helper.gui import App  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/gui_preview.png")

courses = [
    portal.Course(title="网络与新媒体概论", detail="第6次直播课 · 侯若桐 · 2026-12-01 19:30", source="直播课", status="未完成", watch="0分钟"),
    portal.Course(title="形势与政策", detail="第1次直播课 · 孙英（人工智能）· 2026-12-02 19:30", source="直播课", status="未完成", watch="0分钟"),
    portal.Course(title="管理英语3", detail="第4次直播课 · 付必胜 · 2026-12-03 17:30", source="直播课", status="未完成", watch="0分钟"),
    portal.Course(title="广告学概论", detail="第5次直播课 · 张文琦 · 2026-12-03 19:30", source="直播课", status="未完成", watch="0分钟"),
]

app = App()
app.geometry("1220x780+40+40")
app.account_var.set("202400000000");  # 演示用假学号
app.status_var.set("已登录（演示数据）")
snapshot = portal.CourseSnapshot(courses=courses, checked_url="api:liveLessons")
app._fill_tree(snapshot)
app._append_log("接口读取成功：4 节课（直播课）")
app._append_log("共 4 门课：已完成 0，未完成 4")
app._append_log("统计完成")


def shot() -> None:
    app.update()
    x, y = app.winfo_rootx(), app.winfo_rooty()
    w, h = app.winfo_width(), app.winfo_height() - 56
    subprocess.run(["screencapture", "-x", "-o", "-R", "%d,%d,%d,%d" % (x, y, w, h), str(OUT)], check=False)
    app.destroy()


app.after(400, shot)
app.mainloop()
print("saved:", OUT)
