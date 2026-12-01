"""PyInstaller 打包入口。

打包成 windowed（无控制台）程序后，未捕获异常会静默消失，
所以这里兜一层：写 crash.log，并尽量弹窗告诉用户去哪儿看。
"""

from __future__ import annotations

import os
import sys
import traceback


def _crash_log() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "ouchn-course-helper-crash.log")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    except OSError:
        pass
    return path


def _report(message: str) -> None:
    try:
        with open(_crash_log(), "a", encoding="utf-8") as handle:
            handle.write(message + "\n")
    except OSError:
        pass
    try:
        import tkinter.messagebox as mb

        mb.showerror("启动失败", "程序启动时出错，详细信息见：\n%s" % _crash_log())
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    try:
        from ouchn_helper.cli import main as cli_main

        return cli_main()
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        _report(traceback.format_exc())
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
