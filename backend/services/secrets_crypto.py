"""Encryption helpers for provider API keys stored in MongoDB.

Uses Fernet (AES128-CBC + HMAC-SHA256) with a key derived from
KEY_ENCRYPTION_SECRET via SHA-256. If the env var is missing, the app
still boots — encryption_available() returns False and the admin UI
shows a clear warning instead of silently saving plaintext.
"""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken


def encryption_available() -> bool:
    return bool(os.environ.get("KEY_ENCRYPTION_SECRET", "").strip())


def _fernet() -> Fernet | None:
    secret = os.environ.get("KEY_ENCRYPTION_SECRET", "").strip()
    if not secret:
        return None
    derived = hashlib.sha256(secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(derived))


def encrypt(plain: str) -> str:
    f = _fernet()
    if not f:
        raise RuntimeError("KEY_ENCRYPTION_SECRET not configured")
    return f.encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt(token: str) -> str | None:
    f = _fernet()
    if not f or not token:
        return None
    try:
        return f.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def mask_provider_key(key: str) -> str:
    """Show a few leading + trailing chars, redact the middle.

    Example: 'sk-or-v1-abcdef...wxyz' -> 'sk-or****wxyz'.
    """
    if not key:
        return ""
    s = key.strip()
    if len(s) <= 8:
        return "****"
    head = s[:4]
    tail = s[-4:]
    return f"{head}****{tail}"
