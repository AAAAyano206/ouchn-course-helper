"""桌面界面（Tkinter，随 exe 一起打包，用户不需要装任何东西）。

线程约定：
- Tk 主线程只碰控件；
- 所有 Playwright 操作都丢给常驻的 Worker 线程；
- 两个线程之间只通过 queue 通信。
"""

from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, List, Optional

from . import __version__, config, credentials, login, player, portal, progress, session_store
from .api import APIError, OuchnAPI
from .browser import BrowserError, BrowserSession
from .endpoints import PORTAL_BASE

log = logging.getLogger(__name__)


# --------------------------------------------------------------------- 工作线程
class Worker(threading.Thread):
    """常驻线程：持有一个 BrowserSession，按队列执行命令。"""

    def __init__(self, emit: Callable[[tuple], None]) -> None:
        super().__init__(daemon=True)
        self.emit = emit
        self.commands: "queue.Queue[Optional[tuple]]" = queue.Queue()
        self.session: Optional[BrowserSession] = None
        self._stopping = False

    # 主线程调用
    def submit(self, func: Callable[..., None], *args) -> None:
        self.commands.put((func, args))

    def stop(self) -> None:
        self._stopping = True
        self.commands.put(None)

    def log(self, message: str) -> None:
        self.emit(("log", message))

    def is_stopping(self) -> bool:
        """给连播这类长任务用：用户点了关闭就提前收手。"""
        return self._stopping

    # 工作线程
    def run(self) -> None:
        while True:
            item = self.commands.get()
            if item is None or self._stopping:
                break
            func, args = item
            try:
                func(*args)
            except BrowserError as exc:
                self.emit(("log", "浏览器错误：%s" % exc))
                self.emit(("status", "浏览器不可用"))
            except Exception as exc:  # noqa: BLE001 - 兜底，不让线程死掉
                self.emit(("log", "操作失败：%s" % exc))
                log.error("worker 异常：%s", traceback.format_exc())
        # 退出前把浏览器关干净
        if self.session is not None:
            try:
                self.session.close()
            except Exception:  # noqa: BLE001
                pass
            self.session = None

    # 供命令函数使用
    def ensure_session(self) -> BrowserSession:
        if self.session is None:
            self.emit(("log", "正在启动浏览器…"))
            self.session = BrowserSession(on_log=self.log)
            self.session.start()
        return self.session


# ------------------------------------------------------------------------- 主窗口
class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("国开网课进度助手 v%s" % __version__)
        self.geometry("980x720")
        self.minsize(840, 600)

        self.settings = config.load_settings()
        self.ui_queue: "queue.Queue[tuple]" = queue.Queue()
        self.worker = Worker(self.ui_queue.put)
        self.worker.start()

        self.snapshot: Optional[portal.CourseSnapshot] = None
        self._build_ui()
        self._load_saved()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(120, self._drain_queue)

    # ------------------------------------------------------------------ 布局
    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}

        header = ttk.Frame(self)
        header.pack(fill="x", **pad)
        ttk.Label(
            header,
            text="国家开放大学实验学院 · 网课进度助手",
            font=("", 15, "bold"),
        ).pack(side="left")
        self.status_var = tk.StringVar(value="未登录")
        ttk.Label(header, textvariable=self.status_var, foreground="#666").pack(side="right")

        # ---- 登录区
        login_frame = ttk.LabelFrame(self, text="1. 登录")
        login_frame.pack(fill="x", **pad)

        row1 = ttk.Frame(login_frame)
        row1.pack(fill="x", padx=8, pady=4)
        ttk.Label(row1, text="学号 / 账号").pack(side="left")
        self.account_var = tk.StringVar()
        ttk.Entry(row1, textvariable=self.account_var, width=24).pack(side="left", padx=(6, 16))
        ttk.Label(row1, text="密码").pack(side="left")
        self.password_var = tk.StringVar()
        ttk.Entry(row1, textvariable=self.password_var, show="*", width=24).pack(side="left", padx=(6, 16))
        self.remember_pw_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            row1, text="记住密码（存系统凭据管理器）", variable=self.remember_pw_var
        ).pack(side="left")

        row2 = ttk.Frame(login_frame)
        row2.pack(fill="x", padx=8, pady=4)
        ttk.Button(row2, text="程序内登录（自动填表）", command=self.on_login_form).pack(side="left")
        ttk.Button(row2, text="去浏览器登录", command=self.on_login_manual).pack(side="left", padx=8)
        ttk.Button(row2, text="检查登录状态", command=self.on_check_login).pack(side="left")
        ttk.Label(
            row2,
            text="提示：滑块验证需要你本人拖一下，程序不代劳。",
            foreground="#888",
        ).pack(side="left", padx=12)

        # ---- 课程区
        course_frame = ttk.LabelFrame(self, text="2. 课程进度")
        course_frame.pack(fill="both", expand=True, **pad)

        toolbar = ttk.Frame(course_frame)
        toolbar.pack(fill="x", padx=8, pady=4)
        ttk.Button(toolbar, text="刷新进度", command=self.on_refresh).pack(side="left")
        ttk.Button(toolbar, text="导出 CSV", command=lambda: self.on_export("csv")).pack(side="left", padx=8)
        ttk.Button(toolbar, text="导出 Markdown", command=lambda: self.on_export("md")).pack(side="left")
        ttk.Button(toolbar, text="B · 半自动连播", command=self.on_autoplay).pack(side="right")

        columns = ("title", "status", "watch", "detail")
        self.tree = ttk.Treeview(course_frame, columns=columns, show="headings", height=12)
        self.tree.heading("title", text="课程")
        self.tree.heading("status", text="状态")
        self.tree.heading("watch", text="观看进度")
        self.tree.heading("detail", text="详情")
        self.tree.column("title", width=300, anchor="w")
        self.tree.column("status", width=90, anchor="center")
        self.tree.column("watch", width=110, anchor="center")
        self.tree.column("detail", width=430, anchor="w")
        scrollbar = ttk.Scrollbar(course_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=(0, 8))
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=(0, 8))

        # ---- 日志区
        log_frame = ttk.LabelFrame(self, text="3. 运行日志")
        log_frame.pack(fill="both", expand=False, **pad)
        self.log_text = tk.Text(log_frame, height=9, wrap="word", state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=6)

    # ------------------------------------------------------------------ 初始值
    def _load_saved(self) -> None:
        self.account_var.set(config.resolve_account(self.settings))
        if self.settings.remember_password and self.settings.account:
            saved = credentials.load_password(self.settings.account)
            if saved:
                self.password_var.set(saved)
                self.remember_pw_var.set(True)
                self._append_log("已从系统凭据管理器载入密码")
            else:
                self._append_log("本机无法读取已保存的密码，请重新输入")
        if not credentials.keyring_available():
            self._append_log("提示：本机没有可用的系统凭据管理器，「记住密码」会失败，账号密码只保留在内存里。")

    # ------------------------------------------------------------------ UI 队列
    def _drain_queue(self) -> None:
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                elif kind == "status":
                    self.status_var.set(str(payload))
                elif kind == "courses":
                    self._fill_tree(payload)
                elif kind == "busy":
                    self._set_busy(bool(payload))
        except queue.Empty:
            pass
        self.after(120, self._drain_queue)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _fill_tree(self, snapshot: portal.CourseSnapshot) -> None:
        self.snapshot = snapshot
        for item in self.tree.get_children():
            self.tree.delete(item)
        for course in snapshot.courses:
            self.tree.insert(
                "",
                "end",
                values=(course.title, course.percent_text(), course.watch or "-", course.detail),
            )

    def _set_busy(self, busy: bool) -> None:
        self.status_var.set("处理中…" if busy else self.status_var.get())

    # ------------------------------------------------------------------ 动作
    def _collect_credentials(self) -> tuple:
        account = self.account_var.get().strip()
        password = self.password_var.get()
        return account, password

    def _persist_credentials(self, account: str, password: str) -> None:
        self.settings.account = account if self.settings.remember_account else ""
        self.settings.remember_password = bool(self.remember_pw_var.get()) and bool(password)
        try:
            config.save_settings(self.settings)
        except OSError as exc:
            self._append_log("保存设置失败：%s" % exc)
        if self.settings.remember_password:
            try:
                credentials.save_password(account, password)
                self._append_log("密码已交给系统凭据管理器保管")
            except credentials.CredentialError as exc:
                self._append_log("没能保存密码：%s" % exc)
        elif account:
            credentials.delete_password(account)

    def on_login_form(self) -> None:
        account, password = self._collect_credentials()
        if not account:
            messagebox.showinfo("还差一步", "请先填写学号 / 账号。")
            return
        self._persist_credentials(account, password)

        def job() -> None:
            session = self.worker.ensure_session()
            state = login.login_with_form(session, account, password, on_log=self.worker.log, timeout=300)
            self.ui_queue.put(("status", "已登录" if state.logged_in else "未登录"))
            if state.logged_in:
                self.ui_queue.put(("log", "登录成功，可以点「刷新进度」了"))

        self.worker.submit(job)

    def on_login_manual(self) -> None:
        account, password = self._collect_credentials()
        if account:
            self._persist_credentials(account, password)

        def job() -> None:
            session = self.worker.ensure_session()
            state = login.login_manual(session, on_log=self.worker.log, timeout=300)
            self.ui_queue.put(("status", "已登录" if state.logged_in else "未登录"))
            if state.logged_in:
                self.ui_queue.put(("log", "登录成功，可以点「刷新进度」了"))

        self.worker.submit(job)

    def on_check_login(self) -> None:
        def job() -> None:
            token = session_store.load_token()
            if not token:
                self.worker.log("当前状态：未登录（先点「登录」）")
                self.ui_queue.put(("status", "未登录"))
                return
            try:
                info = OuchnAPI(token).user_info()
                name = info.get("name") or info.get("username") or "?"
                self.worker.log("当前状态：已登录（%s）" % name)
                self.ui_queue.put(("status", "已登录：%s" % name))
            except APIError as exc:
                self.worker.log("登录态不可用：%s" % exc)
                self.ui_queue.put(("status", "登录态失效"))

        self.worker.submit(job)

    def on_refresh(self) -> None:
        def job() -> None:
            token = session_store.load_token()
            if not token:
                self.worker.log("本地没有登录态，请先点「登录」完成一次登录")
                self.ui_queue.put(("status", "未登录"))
                return
            self.worker.log("开始读取课程列表（接口）…")
            snapshot = portal.fetch_courses(token=token, on_log=self.worker.log)
            if snapshot.courses:
                self.ui_queue.put(("courses", snapshot))
            self.worker.log(progress.format_report(snapshot))

        self.worker.submit(job)

    def on_export(self, fmt: str) -> None:
        if not self.snapshot or not self.snapshot.courses:
            messagebox.showinfo("还没有数据", "先点「刷新进度」，拿到课程列表再导出。")
            return
        suffix = ".csv" if fmt == "csv" else ".md"
        path = filedialog.asksaveasfilename(
            title="导出进度报告",
            defaultextension=suffix,
            filetypes=[("CSV", "*.csv")] if fmt == "csv" else [("Markdown", "*.md")],
        )
        if not path:
            return
        target = progress.export_any(self.snapshot, fmt=fmt, directory=Path(path).parent)
        self._append_log("已导出：%s" % target)

    def on_autoplay(self) -> None:
        """B 方案：半自动连播。只负责「打开」，不伪造进度。"""
        token = session_store.load_token()
        if not token:
            messagebox.showinfo("还没登录", "先点「程序内登录」登录一次，再回来连播。")
            return
        if not self.snapshot or not self.snapshot.courses:
            messagebox.showinfo("还没有数据", "先点「刷新进度」把课程读出来。")
            return
        pending = [c for c in self.snapshot.courses if not c.finished]
        if not pending:
            messagebox.showinfo("都完成了", "当前没有未完成的课。")
            return
        confirmed = messagebox.askyesno(
            "B · 半自动连播",
            "本喵会依次用系统浏览器打开 %d 节未完成课程：\n"
            "· 直播当天 / 直播中 → 打开直播间\n"
            "· 直播结束后 → 打开回放\n"
            "· 一节变成「已完成」后自动打开下一节\n\n"
            "不会伪造进度，也不代替你听课。要继续吗？" % len(pending),
        )
        if not confirmed:
            return

        def job() -> None:
            api = OuchnAPI(token)
            result = player.autoplay(
                api,
                on_log=self.worker.log,
                should_stop=lambda: self.worker.is_stopping(),
                poll_seconds=max(30, int(self.settings.autoplay_seconds_between)),
            )
            if result.stopped:
                self.worker.log("连播已停止")
            else:
                self.worker.log(
                    "连播结束：打开 %d 节，完成 %d 节，出错 %d 条"
                    % (len(result.opened), len(result.finished), len(result.errors))
                )

        self.worker.submit(job)

    # ------------------------------------------------------------------ 关闭
    def _on_close(self) -> None:
        try:
            self.worker.stop()
            self.worker.join(timeout=8)
        except Exception:  # noqa: BLE001
            pass
        self.destroy()


def main() -> int:
    app = App()
    app.mainloop()
    return 0
