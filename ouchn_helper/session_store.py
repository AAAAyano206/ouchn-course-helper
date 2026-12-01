"""登录态（token）的本地存取。

只存 token（一次登录可复用约 7 天），不存密码。文件权限收紧到 600。
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

from . import config

TOKEN_COOKIE = "token"


def _path():
    return config.app_dir() / "session.json"


def save_token(token: str, account: str = "") -> None:
    """把 token 写进本地 session.json。"""
    if not token:
        return
    path = _path()
    data = {
        "token": token,
        "account": account,
        "saved_at": int(time.time()),
    }
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_token() -> str:
    """读出本地 token，没有或损坏就返回空串。"""
    path = _path()
    if not path.exists():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return ""
    return str(data.get("token") or "")


def load_session() -> dict[str, Any]:
    path = _path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}


def clear_token() -> None:
    path = _path()
    try:
        path.unlink()
    except OSError:
        pass


def token_from_cookies(cookies: list[dict[str, Any]]) -> str:
    """从 cookie 列表里挑出学生空间的 token。"""
    for c in cookies:
        if c.get("name") == TOKEN_COOKIE and "ouchn" in (c.get("domain") or ""):
            return str(c.get("value") or "")
    return ""


def persist_from_session(browser_session: Any, account: str = "") -> str:
    """登录成功后调用：把浏览器里的 token 落到本地。"""
    try:
        cookies = browser_session.context.cookies()
    except Exception:  # noqa: BLE001
        return ""
    token = token_from_cookies(cookies)
    if token:
        save_token(token, account)
    return token
