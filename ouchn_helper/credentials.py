"""凭证处理。

铁律：
1. 密码绝不硬编码、绝不写进仓库、绝不写进日志或导出文件。
2. 勾选「记住密码」时优先交给操作系统凭据管理器（keyring）。
3. 凭据管理器不可用时，宁可不保存，也不退化成明文文件。
"""

from __future__ import annotations

import logging
from typing import Optional

log = logging.getLogger(__name__)

SERVICE_NAME = "ouchn-course-helper"


class CredentialError(RuntimeError):
    """凭据存储不可用。"""


def _load_keyring():
    try:
        import keyring  # type: ignore
    except ImportError:  # pragma: no cover - 取决于运行环境
        return None
    return keyring


def keyring_available() -> bool:
    """判断系统凭据管理器是否真的能读写。"""
    keyring = _load_keyring()
    if keyring is None:
        return False
    try:
        backend = keyring.get_keyring()
        # 失败后端（fail.Keyring）会让一切写入抛异常，提前识别。
        name = type(backend).__module__ + "." + type(backend).__name__
        if "fail" in name.lower():
            return False
        keyring.get_password(SERVICE_NAME, "__probe__")
        return True
    except Exception:  # noqa: BLE001 - 各种后端异常都按不可用处理
        return False


def save_password(account: str, password: str) -> None:
    """把密码存进系统凭据管理器；不可用时抛 CredentialError。"""
    if not account:
        raise CredentialError("账号为空，无法保存密码")
    keyring = _load_keyring()
    if keyring is None or not keyring_available():
        raise CredentialError("本机没有可用的系统凭据管理器，密码不会被保存")
    keyring.set_password(SERVICE_NAME, account, password)


def load_password(account: str) -> Optional[str]:
    """读取已保存的密码；没有或不可读时返回 None。"""
    if not account:
        return None
    keyring = _load_keyring()
    if keyring is None or not keyring_available():
        return None
    try:
        return keyring.get_password(SERVICE_NAME, account)
    except Exception:  # noqa: BLE001
        log.warning("读取凭据失败，按未保存处理")
        return None


def delete_password(account: str) -> None:
    if not account:
        return
    keyring = _load_keyring()
    if keyring is None:
        return
    try:
        keyring.delete_password(SERVICE_NAME, account)
    except Exception:  # noqa: BLE001 - 不存在就算了
        pass


def mask(secret: str) -> str:
    """给日志用的脱敏显示，绝不输出完整密码。"""
    if not secret:
        return ""
    if len(secret) <= 2:
        return "*" * len(secret)
    return secret[0] + "*" * (len(secret) - 2) + secret[-1]
