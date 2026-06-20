"""AI API Gateway — FastAPI backend.

Exposes:
  - /api/health
  - /api/v1/models
  - /api/v1/chat/completions
  - /api/admin/login
  - /api/admin/usage
  - /api/admin/logs
  - /api/admin/providers
  - /api/admin/aliases
  - /api/admin/settings

All AI provider keys live only in environment variables. The frontend
never sees raw keys — it only sees masked / configured-status data.
"""
from __future__ import annotations

import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from starlette.middleware.cors import CORSMiddleware

from aliases import DEFAULT_ALIASES, PROVIDERS, get_provider_config_static
from auth import (
    create_admin_token,
    gateway_key_dependency,
    hash_key_id,
    mask_key,
    require_admin,
    verify_admin_password,
)
from providers import (
    ProviderError,
    call_provider,
    test_provider_credentials,
)
from rate_limit import rate_limiter
from services.provider_secrets import (
    delete_provider_secret,
    list_provider_secret_status,
    provider_secret_status,
    record_test_result,
    resolve_provider_key,
    save_provider_secret,
)
from services.secrets_crypto import encryption_available

# Logging --------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("ai_api_gateway")

# Mongo ----------------------------------------------------------------------
mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

# App ------------------------------------------------------------------------
app = FastAPI(title="AI API Gateway", version="0.1.0")
api_router = APIRouter(prefix="/api")


# Pydantic models ------------------------------------------------------------
class ChatMessage(BaseModel):
    role: str
    content: Any  # str or list (OpenAI multi-modal); we keep flexible


class ChatCompletionRequest(BaseModel):
    model: str
    messages: list[ChatMessage]
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    stream: Optional[bool] = False


class AdminLoginRequest(BaseModel):
    password: str


# Helpers --------------------------------------------------------------------
def gw_error(message: str, type_: str, code: str | None = None) -> dict:
    err = {"message": message, "type": type_}
    if code:
        err["code"] = code
    return {"error": err}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _alias_to_provider_doc(alias: dict) -> dict:
    """Drop internal MongoDB fields when serializing."""
    return {
        "alias": alias.get("alias"),
        "description": alias.get("description", ""),
        "provider": alias.get("provider"),
        "provider_model": alias.get("provider_model"),
        "fallback_provider": alias.get("fallback_provider"),
        "fallback_model": alias.get("fallback_model"),
        "enabled": alias.get("enabled", True),
    }


async def get_alias(alias_id: str) -> dict | None:
    doc = await db.model_aliases.find_one({"alias": alias_id})
    if doc:
        return _alias_to_provider_doc(doc)
    for a in DEFAULT_ALIASES:
        if a["alias"] == alias_id:
            return a
    return None


async def list_aliases() -> list[dict]:
    docs = await db.model_aliases.find({}).to_list(length=100)
    if docs:
        return [_alias_to_provider_doc(d) for d in docs]
    return list(DEFAULT_ALIASES)


# Health ---------------------------------------------------------------------
@api_router.get("/health")
async def health():
    return {"status": "ok", "service": "ai-api-gateway"}


# /v1/models -----------------------------------------------------------------
@api_router.get("/v1/models")
async def list_models(_=Depends(gateway_key_dependency)):
    aliases = await list_aliases()
    return {
        "object": "list",
        "data": [
            {
                "id": a["alias"],
                "object": "model",
                "owned_by": "gateway",
            }
            for a in aliases
            if a.get("enabled", True)
        ],
    }


# /v1/chat/completions -------------------------------------------------------
def _validate_request_size(messages: list[ChatMessage]) -> None:
    max_msgs = int(os.environ.get("MAX_MESSAGES_PER_REQUEST", "64"))
    max_chars = int(os.environ.get("MAX_TOTAL_CHARS", "24000"))
    if len(messages) == 0:
        raise HTTPException(
            status_code=400,
            detail=gw_error("messages must not be empty.", "invalid_request_error"),
        )
    if len(messages) > max_msgs:
        raise HTTPException(
            status_code=413,
            detail=gw_error(
                f"Too many messages (max {max_msgs}).", "invalid_request_error"
            ),
        )
    total = 0
    for m in messages:
        if isinstance(m.content, str):
            total += len(m.content)
        elif isinstance(m.content, list):
            for part in m.content:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    total += len(part["text"])
    if total > max_chars:
        raise HTTPException(
            status_code=413,
            detail=gw_error(
                f"Total content too large (max {max_chars} chars).",
                "invalid_request_error",
            ),
        )


def _extract_usage(provider_response: dict) -> tuple[dict, str]:
    usage = provider_response.get("usage") if isinstance(provider_response, dict) else None
    if isinstance(usage, dict) and any(
        k in usage for k in ("prompt_tokens", "completion_tokens", "total_tokens")
    ):
        return {
            "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
            "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
            "total_tokens": int(usage.get("total_tokens", 0) or 0),
        }, "provider"
    return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}, "unavailable"


async def _write_log(entry: dict) -> None:
    try:
        await db.request_logs.insert_one(entry)
    except Exception as exc:  # logging must never break responses
        logger.warning("Failed to write request log: %s", exc)


@api_router.post("/v1/chat/completions")
async def chat_completions(
    payload: ChatCompletionRequest,
    request: Request,
    key=Depends(gateway_key_dependency),
):
    # Rate limit (per masked key id)
    ok, limit, retry_after = rate_limiter.check(key["key_id"])
    if not ok:
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": str(retry_after)},
            content=gw_error(
                f"Rate limit exceeded ({limit} requests/min).",
                "rate_limit_error",
                code="rate_limited",
            ),
        )

    _validate_request_size(payload.messages)

    alias = await get_alias(payload.model)
    if not alias or not alias.get("enabled", True):
        raise HTTPException(
            status_code=400,
            detail=gw_error(
                "Model alias not allowed.",
                "invalid_request_error",
                code="invalid_model",
            ),
        )

    if payload.stream:
        logger.info(
            "Stream requested but downgraded to non-streaming (MVP limitation)."
        )

    messages_json = [m.model_dump() for m in payload.messages]

    primary_provider = alias["provider"]
    primary_model = alias["provider_model"]
    fallback_provider_id = alias.get("fallback_provider")
    fallback_model = alias.get("fallback_model")
    timeout_s = int(os.environ.get("PROVIDER_TIMEOUT_SECONDS", "60"))

    started = time.perf_counter()
    used_provider = primary_provider
    used_model = primary_model
    fallback_used = False
    primary_error_msg: str | None = None

    primary_api_key, primary_key_source = await resolve_provider_key(
        db, primary_provider
    )

    try:
        provider_resp, _ = await call_provider(
            primary_provider,
            primary_model,
            primary_api_key,
            messages_json,
            payload.temperature,
            payload.max_tokens,
            timeout_s,
        )
    except ProviderError as primary_err:
        primary_error_msg = primary_err.message
        # Try fallback if available and retryable
        if (
            primary_err.retryable
            and fallback_provider_id
            and fallback_model
            and fallback_provider_id != primary_provider
        ):
            fb_api_key, _ = await resolve_provider_key(db, fallback_provider_id)
            try:
                provider_resp, _ = await call_provider(
                    fallback_provider_id,
                    fallback_model,
                    fb_api_key,
                    messages_json,
                    payload.temperature,
                    payload.max_tokens,
                    timeout_s,
                )
                used_provider = fallback_provider_id
                used_model = fallback_model
                fallback_used = True
            except ProviderError as fb_err:
                latency_ms = int((time.perf_counter() - started) * 1000)
                combined = (
                    f"primary={primary_err.message} | fallback={fb_err.message}"
                )
                await _write_log({
                    "id": str(uuid.uuid4()),
                    "timestamp": _now_iso(),
                    "gateway_key_id": key["key_id"],
                    "requested_model_alias": payload.model,
                    "resolved_provider": primary_provider,
                    "resolved_provider_model": primary_model,
                    "fallback_used": True,
                    "fallback_provider": fallback_provider_id,
                    "fallback_model": fallback_model,
                    "status_code": 503,
                    "latency_ms": latency_ms,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "usage_source": "unavailable",
                    "error_message": combined[:500],
                })
                # Use 503 (PRD recommendation) to avoid Cloudflare HTML wrap on 502.
                return JSONResponse(
                    status_code=503,
                    content=gw_error(
                        "All providers failed.",
                        "provider_error",
                        code=fb_err.code or "provider_failed",
                    ),
                )
        else:
            latency_ms = int((time.perf_counter() - started) * 1000)
            await _write_log({
                "id": str(uuid.uuid4()),
                "timestamp": _now_iso(),
                "gateway_key_id": key["key_id"],
                "requested_model_alias": payload.model,
                "resolved_provider": primary_provider,
                "resolved_provider_model": primary_model,
                "fallback_used": False,
                "fallback_provider": None,
                "fallback_model": None,
                "status_code": 503,
                "latency_ms": latency_ms,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "usage_source": "unavailable",
                "error_message": primary_err.message[:500],
            })
            return JSONResponse(
                status_code=503,
                content=gw_error(
                    primary_err.message,
                    "provider_error",
                    code=primary_err.code or "provider_failed",
                ),
            )

    latency_ms = int((time.perf_counter() - started) * 1000)
    usage, usage_source = _extract_usage(provider_resp)

    # Normalize response into OpenAI-compatible shape while preserving the
    # provider's choices array when available.
    choices = provider_resp.get("choices") if isinstance(provider_resp, dict) else None
    if not choices:
        # Fallback synthetic choice
        choices = [
            {
                "index": 0,
                "message": {"role": "assistant", "content": ""},
                "finish_reason": "stop",
            }
        ]
    response_payload = {
        "id": provider_resp.get("id")
        or f"chatcmpl_gw_{uuid.uuid4().hex[:24]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": payload.model,  # return the alias to caller
        "choices": choices,
        "usage": usage,
    }

    await _write_log({
        "id": str(uuid.uuid4()),
        "timestamp": _now_iso(),
        "gateway_key_id": key["key_id"],
        "requested_model_alias": payload.model,
        "resolved_provider": used_provider,
        "resolved_provider_model": used_model,
        "fallback_used": fallback_used,
        "fallback_provider": fallback_provider_id if fallback_used else None,
        "fallback_model": fallback_model if fallback_used else None,
        "primary_error": primary_error_msg[:500] if primary_error_msg else None,
        "status_code": 200,
        "latency_ms": latency_ms,
        "prompt_tokens": usage["prompt_tokens"],
        "completion_tokens": usage["completion_tokens"],
        "total_tokens": usage["total_tokens"],
        "usage_source": usage_source,
        "error_message": None,
    })

    return response_payload


# Admin ----------------------------------------------------------------------
@api_router.post("/admin/login")
async def admin_login(body: AdminLoginRequest):
    if not verify_admin_password(body.password):
        raise HTTPException(status_code=401, detail="Invalid admin password")
    token, expires = create_admin_token()
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires.isoformat(),
    }


@api_router.get("/admin/me")
async def admin_me(_=Depends(require_admin)):
    return {"role": "admin"}


@api_router.get("/admin/usage")
async def admin_usage(_=Depends(require_admin)):
    total = await db.request_logs.count_documents({})
    success = await db.request_logs.count_documents({"status_code": {"$lt": 400}})
    failed = total - success
    fallback_count = await db.request_logs.count_documents({"fallback_used": True})

    # Aggregate average latency and tokens
    pipeline = [
        {
            "$group": {
                "_id": None,
                "avg_latency": {"$avg": "$latency_ms"},
                "total_tokens": {"$sum": "$total_tokens"},
                "prompt_tokens": {"$sum": "$prompt_tokens"},
                "completion_tokens": {"$sum": "$completion_tokens"},
            }
        }
    ]
    agg = await db.request_logs.aggregate(pipeline).to_list(length=1)
    stats = agg[0] if agg else {}

    # Per-alias breakdown
    alias_pipeline = [
        {
            "$group": {
                "_id": "$requested_model_alias",
                "count": {"$sum": 1},
                "success": {
                    "$sum": {"$cond": [{"$lt": ["$status_code", 400]}, 1, 0]}
                },
                "avg_latency": {"$avg": "$latency_ms"},
                "total_tokens": {"$sum": "$total_tokens"},
            }
        },
        {"$sort": {"count": -1}},
    ]
    alias_rows = await db.request_logs.aggregate(alias_pipeline).to_list(length=50)

    return {
        "total_requests": total,
        "success": success,
        "failed": failed,
        "success_rate": round((success / total) * 100, 2) if total else 0.0,
        "error_rate": round((failed / total) * 100, 2) if total else 0.0,
        "avg_latency_ms": round(stats.get("avg_latency") or 0, 1),
        "fallback_used": fallback_count,
        "estimated_total_tokens": int(stats.get("total_tokens") or 0),
        "prompt_tokens": int(stats.get("prompt_tokens") or 0),
        "completion_tokens": int(stats.get("completion_tokens") or 0),
        "by_alias": [
            {
                "alias": r["_id"],
                "count": r["count"],
                "success": r["success"],
                "avg_latency_ms": round(r.get("avg_latency") or 0, 1),
                "total_tokens": int(r.get("total_tokens") or 0),
            }
            for r in alias_rows
        ],
    }


@api_router.get("/admin/logs")
async def admin_logs(
    _=Depends(require_admin),
    limit: int = 50,
    offset: int = 0,
    alias: str | None = None,
    provider: str | None = None,
    status_code: int | None = None,
):
    limit = max(1, min(limit, 200))
    query: dict[str, Any] = {}
    if alias:
        query["requested_model_alias"] = alias
    if provider:
        query["resolved_provider"] = provider
    if status_code is not None:
        query["status_code"] = status_code

    cursor = (
        db.request_logs.find(query, {"_id": 0})
        .sort("timestamp", -1)
        .skip(offset)
        .limit(limit)
    )
    items = await cursor.to_list(length=limit)
    total = await db.request_logs.count_documents(query)
    return {"total": total, "limit": limit, "offset": offset, "items": items}


@api_router.get("/admin/providers")
async def admin_providers(_=Depends(require_admin)):
    secret_statuses = await list_provider_secret_status(db)
    by_id = {s["provider_id"]: s for s in secret_statuses}
    out = []
    for p in PROVIDERS:
        sec = by_id.get(p["id"]) or {}
        configured = bool(sec.get("configured"))
        active = configured and p["adapter"] == "openai_compatible"
        out.append({
            "id": p["id"],
            "name": p["name"],
            "adapter": p["adapter"],
            "env_var": p["env_var"],
            "configured": configured,
            "active": active,
            "source": sec.get("source", "none"),
            "masked_key": sec.get("masked_key", ""),
            "last_updated": sec.get("last_updated"),
            "last_test": sec.get("last_test"),
        })
    return {
        "providers": out,
        "encryption_available": encryption_available(),
    }


class ProviderSecretSaveRequest(BaseModel):
    api_key: str


@api_router.get("/admin/provider-secrets/status")
async def admin_provider_secrets_status(_=Depends(require_admin)):
    return {
        "encryption_available": encryption_available(),
        "providers": await list_provider_secret_status(db),
    }


@api_router.post("/admin/provider-secrets/{provider_id}")
async def admin_save_provider_secret(
    provider_id: str,
    body: ProviderSecretSaveRequest,
    _=Depends(require_admin),
):
    if not encryption_available():
        raise HTTPException(
            status_code=400,
            detail=gw_error(
                "Provider key encryption is not configured. Set KEY_ENCRYPTION_SECRET in backend/.env and restart.",
                "invalid_request_error",
                code="encryption_unavailable",
            ),
        )
    try:
        status_doc = await save_provider_secret(db, provider_id, body.api_key)
    except ValueError as exc:
        code = str(exc)
        msg = {
            "unknown_provider": "Unknown provider.",
            "empty_key": "Provider key must not be empty.",
        }.get(code, "Invalid request.")
        raise HTTPException(
            status_code=400,
            detail=gw_error(msg, "invalid_request_error", code=code),
        )
    except RuntimeError:
        raise HTTPException(
            status_code=400,
            detail=gw_error(
                "Encryption is unavailable.",
                "invalid_request_error",
                code="encryption_unavailable",
            ),
        )
    logger.info("Provider secret saved for '%s' (source=db)", provider_id)
    return status_doc


@api_router.delete("/admin/provider-secrets/{provider_id}")
async def admin_delete_provider_secret(
    provider_id: str, _=Depends(require_admin)
):
    try:
        status_doc = await delete_provider_secret(db, provider_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=gw_error(
                "Unknown provider.",
                "invalid_request_error",
                code="unknown_provider",
            ),
        )
    logger.info("Provider secret deleted for '%s'", provider_id)
    return status_doc


@api_router.post("/admin/provider-secrets/{provider_id}/test")
async def admin_test_provider_secret(
    provider_id: str, _=Depends(require_admin)
):
    cfg = get_provider_config_static(provider_id)
    if not cfg:
        raise HTTPException(
            status_code=400,
            detail=gw_error(
                "Unknown provider.",
                "invalid_request_error",
                code="unknown_provider",
            ),
        )
    api_key, source = await resolve_provider_key(db, provider_id)
    if not api_key:
        return {"ok": False, "source": "none", "message": "Provider is unconfigured."}
    ok, msg = await test_provider_credentials(provider_id, api_key)
    await record_test_result(db, provider_id, ok, msg)
    return {"ok": ok, "source": source, "message": msg}


@api_router.get("/admin/aliases")
async def admin_aliases(_=Depends(require_admin)):
    aliases = await list_aliases()
    return {"aliases": aliases}


@api_router.get("/admin/settings")
async def admin_settings(_=Depends(require_admin)):
    secret_statuses = await list_provider_secret_status(db)
    return {
        "rate_limit_per_minute": int(os.environ.get("RATE_LIMIT_PER_MINUTE", "60")),
        "max_messages_per_request": int(
            os.environ.get("MAX_MESSAGES_PER_REQUEST", "64")
        ),
        "max_total_chars": int(os.environ.get("MAX_TOTAL_CHARS", "24000")),
        "provider_timeout_seconds": int(
            os.environ.get("PROVIDER_TIMEOUT_SECONDS", "60")
        ),
        "default_gateway_key_masked": mask_key(
            os.environ.get("DEFAULT_GATEWAY_KEY", "")
        ),
        "default_gateway_key_id": hash_key_id(
            os.environ.get("DEFAULT_GATEWAY_KEY", "x")
        ),
        "providers_configured": [
            s["provider_id"] for s in secret_statuses if s["configured"]
        ],
        "encryption_available": encryption_available(),
    }


# Wire-up --------------------------------------------------------------------
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exc_handler(request: Request, exc: HTTPException):
    # If detail is already a dict (gw_error shape), pass through.
    if isinstance(exc.detail, dict):
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content=gw_error(str(exc.detail), "invalid_request_error")
        if exc.status_code < 500
        else gw_error("Internal server error.", "internal_server_error"),
    )


@app.exception_handler(Exception)
async def unhandled_exc_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error")
    return JSONResponse(
        status_code=500,
        content=gw_error("Internal server error.", "internal_server_error"),
    )


@app.on_event("startup")
async def startup() -> None:
    # Indexes
    try:
        await db.request_logs.create_index("timestamp")
        await db.request_logs.create_index("gateway_key_id")
        await db.request_logs.create_index("requested_model_alias")
    except Exception as exc:
        logger.warning("Index creation skipped: %s", exc)
    # Seed default aliases if collection empty
    count = await db.model_aliases.count_documents({})
    if count == 0:
        await db.model_aliases.insert_many(
            [{**a} for a in DEFAULT_ALIASES]
        )
        logger.info("Seeded %d default aliases.", len(DEFAULT_ALIASES))


@app.on_event("shutdown")
async def shutdown() -> None:
    client.close()
