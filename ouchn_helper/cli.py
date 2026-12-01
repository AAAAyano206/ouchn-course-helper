"""命令行入口。

- 不带参数：启动图形界面（打包成 exe 后双击就是这个行为）。
- `--cli`：无界面模式，适合调试和脚本调用。
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from . import __version__, config, credentials, login, player, progress, portal, session_store
from .api import OuchnAPI
from .browser import BrowserError, BrowserSession

log = logging.getLogger(__name__)


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(message)s",
    )


def _run_cli(args: argparse.Namespace) -> int:
    settings = config.load_settings()
    account = args.account or config.resolve_account(settings)
    password = args.password or credentials.load_password(account) or ""

    session = BrowserSession(channel=args.channel, on_log=lambda m: print("·", m))
    try:
        session.start()
        if args.login == "manual":
            state = login.login_manual(session, on_log=lambda m: print("·", m), timeout=args.timeout)
        elif args.login == "form":
            state = login.login_with_form(
                session, account, password, on_log=lambda m: print("·", m), timeout=args.timeout
            )
        elif args.login == "check":
            ok = login.probe_login(session)
            print("已登录" if ok else "未登录或登录已过期")
            return 0 if ok else 1
        else:
            state = login.LoginState(login.probe_login(session), "", "复用本地会话")
        print(state.message)
        if not state.logged_in:
            return 1

        snapshot = portal.fetch_courses(session, on_log=lambda m: print("·", m))
        print(progress.format_report(snapshot))
        if snapshot.courses and args.export:
            target = progress.export_any(snapshot, fmt=args.export, directory=Path(args.output_dir or "."))
            print("已导出：%s" % target)

        if args.autoplay:
            token = session_store.load_token()
            if not token:
                print("需要先登录一次：ouchn-course-helper --cli --login form", file=sys.stderr)
                return 2
            print("开始半自动连播（B 方案）：系统浏览器会依次打开未完成的课")
            result = player.autoplay(OuchnAPI(token), on_log=lambda m: print("·", m))
            print(
                "连播结束：打开 %d 节，完成 %d 节，跳过 %d 节，出错 %d 条"
                % (len(result.opened), len(result.finished), len(result.skipped), len(result.errors))
            )

        return 0 if snapshot.courses else 2
    except BrowserError as exc:
        print("浏览器错误：%s" % exc, file=sys.stderr)
        return 3
    finally:
        session.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ouchn-course-helper",
        description="国家开放大学实验学院网课进度助手：安全登录、进度汇总、自动播放辅助",
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    parser.add_argument("--gui", action="store_true", help="启动图形界面（默认行为）")
    parser.add_argument("--cli", action="store_true", help="无界面模式")
    parser.add_argument("--login", choices=["auto", "form", "manual", "check"], default="auto",
                        help="登录方式：auto 复用会话 / form 程序内填表 / manual 浏览器登录 / check 只检查")
    parser.add_argument("--account", default="", help="学号 / 账号（不给就读本地设置）")
    parser.add_argument("--password", default="", help="密码（不给就读系统凭据管理器；不建议写在命令行历史里）")
    parser.add_argument("--channel", default="", help="浏览器内核：msedge / chrome，留空自动探测")
    parser.add_argument("--export", choices=["csv", "md"], default="", help="抓完自动导出报告")
    parser.add_argument("--output-dir", default="", help="导出目录")
    parser.add_argument("--timeout", type=int, default=300, help="等待登录的超时秒数")
    parser.add_argument("--autoplay", action="store_true",
                        help="（实验性）登录后按顺序播放章节；遇到验证码/弹题会停下。默认关闭")
    parser.add_argument("--course-url", default="", help="配合 --autoplay：从哪门课开始，留空用第一门课")
    parser.add_argument("-v", "--verbose", action="store_true", help="输出调试日志")
    return parser


def run(args: argparse.Namespace) -> int:
    if args.cli or any([args.login != "auto", args.export, args.account, args.password, args.autoplay]):
        return _run_cli(args)
    return main_gui()


def main_gui() -> int:
    from .gui import main as gui_main

    return gui_main()


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logging(args.verbose)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
