"""Admin JWT auth + gateway-key auth utilities."""
from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException, Request, status

JWT_ALGORITHM = "HS256"
ADMIN_TOKEN_TTL_HOURS = 24


def _jwt_secret() -> str:
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET not configured")
    return secret


def create_admin_token() -> tuple[str, datetime]:
    expires = datetime.now(timezone.utc) + timedelta(hours=ADMIN_TOKEN_TTL_HOURS)
    payload = {
        "sub": "admin",
        "role": "admin",
        "exp": expires,
        "type": "access",
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=JWT_ALGORITHM), expires


def verify_admin_password(plain: str) -> bool:
    expected = os.environ.get("ADMIN_PASSWORD", "")
    if not expected:
        return False
    return hmac.compare_digest(plain.encode("utf-8"), expected.encode("utf-8"))


def require_admin(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, _jwt_secret(), algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload.get("role") != "admin" or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return payload


# Gateway key utilities ------------------------------------------------------

def _allowed_gateway_keys() -> list[str]:
    keys: list[str] = []
    default = os.environ.get("DEFAULT_GATEWAY_KEY", "").strip()
    if default:
        keys.append(default)
    # Allow additional comma-separated keys via GATEWAY_KEYS
    extras = os.environ.get("GATEWAY_KEYS", "")
    for k in extras.split(","):
        k = k.strip()
        if k:
            keys.append(k)
    return keys


def hash_key_id(key: str) -> str:
    """Stable, non-reversible short id for a gateway key (for logs/UI)."""
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return f"gwk_{digest[:12]}"


def mask_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "gw_****"
    return f"{key[:6]}****{key[-4:]}"


def verify_gateway_key(authorization: str | None) -> str:
    """Return the matched raw gateway key (used only in-memory, never logged)."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "message": "Missing Authorization Bearer gateway key.",
                    "type": "authentication_error",
                }
            },
        )
    token = authorization.split(" ", 1)[1].strip()
    for allowed in _allowed_gateway_keys():
        if hmac.compare_digest(token, allowed):
            return token
    raise HTTPException(
        status_code=401,
        detail={
            "error": {
                "message": "Invalid gateway key.",
                "type": "authentication_error",
            }
        },
    )


async def gateway_key_dependency(request: Request) -> dict:
    auth = request.headers.get("Authorization")
    raw = verify_gateway_key(auth)
    return {"raw": raw, "key_id": hash_key_id(raw), "masked": mask_key(raw)}
