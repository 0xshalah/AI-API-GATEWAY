"""Provider-secret persistence service.

Resolution order when calling a provider:
  1. Encrypted provider key in MongoDB (collection: provider_secrets)
  2. backend/.env provider key
  3. Unconfigured
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

from aliases import PROVIDERS, get_provider_config_static
from services.secrets_crypto import (
    decrypt,
    encrypt,
    encryption_available,
    mask_provider_key,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def resolve_provider_key(db, provider_id: str) -> tuple[str | None, str]:
    """Return (api_key, source) where source ∈ {'db', 'env', 'none'}."""
    if encryption_available():
        doc = await db.provider_secrets.find_one({"provider_id": provider_id})
        if doc and doc.get("ciphertext"):
            plain = decrypt(doc["ciphertext"])
            if plain:
                return plain, "db"

    cfg = get_provider_config_static(provider_id)
    if cfg:
        env_key = os.environ.get(cfg["env_var"], "").strip()
        if env_key:
            return env_key, "env"
    return None, "none"


async def provider_secret_status(db, provider_id: str) -> dict:
    cfg = get_provider_config_static(provider_id)
    if not cfg:
        return {
            "provider_id": provider_id,
            "configured": False,
            "source": "none",
            "masked_key": "",
            "last_updated": None,
            "last_test": None,
        }
    api_key, source = await resolve_provider_key(db, provider_id)
    doc = await db.provider_secrets.find_one({"provider_id": provider_id}) if source == "db" else None
    return {
        "provider_id": provider_id,
        "configured": bool(api_key),
        "source": source,
        "masked_key": mask_provider_key(api_key) if api_key else "",
        "last_updated": (doc or {}).get("updated_at") if doc else None,
        "last_test": (doc or {}).get("last_test") if doc else None,
    }


async def list_provider_secret_status(db) -> list[dict]:
    return [await provider_secret_status(db, p["id"]) for p in PROVIDERS]


async def save_provider_secret(db, provider_id: str, raw_key: str) -> dict:
    if not encryption_available():
        raise RuntimeError("encryption_unavailable")
    cfg = get_provider_config_static(provider_id)
    if not cfg:
        raise ValueError("unknown_provider")
    key = (raw_key or "").strip()
    if not key:
        raise ValueError("empty_key")

    ciphertext = encrypt(key)
    now = _now()
    await db.provider_secrets.update_one(
        {"provider_id": provider_id},
        {
            "$set": {
                "provider_id": provider_id,
                "ciphertext": ciphertext,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    return await provider_secret_status(db, provider_id)


async def delete_provider_secret(db, provider_id: str) -> dict:
    cfg = get_provider_config_static(provider_id)
    if not cfg:
        raise ValueError("unknown_provider")
    await db.provider_secrets.delete_one({"provider_id": provider_id})
    return await provider_secret_status(db, provider_id)


async def record_test_result(
    db, provider_id: str, ok: bool, message: str
) -> None:
    if not await db.provider_secrets.find_one({"provider_id": provider_id}):
        # Only attach last_test to db-stored entries; .env entries stay clean.
        return
    await db.provider_secrets.update_one(
        {"provider_id": provider_id},
        {
            "$set": {
                "last_test": {
                    "ok": ok,
                    "message": message[:300],
                    "at": _now(),
                }
            }
        },
    )
