"""本地配置与数据目录。

所有用户数据（登录态、设置、导出报告）都放在系统标准的用户数据目录里，
绝不分散到项目目录，也绝不进入 git。

    Windows : %APPDATA%\\ouchn-course-helper
    macOS   : ~/Library/Application Support/ouchn-course-helper
    Linux   : ~/.config/ouchn-course-helper
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional


APP_NAME = "ouchn-course-helper"
SETTINGS_FILE = "settings.json"


def app_dir() -> Path:
    """返回应用数据目录，并确保它存在。"""
    override = os.environ.get("OUCHN_HELPER_HOME")
    if override:
        base = Path(override).expanduser()
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def profile_dir() -> Path:
    """Playwright 持久化浏览器 profile 目录（保存登录 cookie）。"""
    path = app_dir() / "browser-profile"
    path.mkdir(parents=True, exist_ok=True)
    return path


def dump_dir() -> Path:
    """调试用：抓到的页面 HTML 落盘位置。"""
    path = app_dir() / "dumps"
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass
class Settings:
    """用户设置。这里只放「可以公开看」的东西，密码永远不在这里。"""

    account: str = ""
    remember_account: bool = True
    remember_password: bool = False
    browser_channel: str = ""  # 空 = 自动探测；可填 msedge / chrome / chromium
    preferred_login: str = "auto"  # auto / manual
    last_dump: str = ""
    autoplay_enabled: bool = False
    autoplay_seconds_between: int = 8
    export_format: str = "csv"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Settings":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        clean = {k: v for k, v in (data or {}).items() if k in known}
        return cls(**clean)


def settings_path() -> Path:
    return app_dir() / SETTINGS_FILE


def load_settings() -> Settings:
    path = settings_path()
    if not path.exists():
        return Settings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return Settings.from_dict(raw)
    except (OSError, ValueError):
        return Settings()


def save_settings(settings: Settings) -> None:
    path = settings_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(settings.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def resolve_account(settings: Settings) -> str:
    """返回要显示在输入框里的账号。"""
    if settings.remember_account and settings.account:
        return settings.account
    return ""
