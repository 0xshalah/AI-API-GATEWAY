"""Provider adapters.

For MVP we support an OpenAI-compatible adapter that works for OpenAI,
OpenRouter, Groq, and Gemini's OpenAI-compatible endpoint. The Anthropic
native adapter exists as a structure stub only and is not active in MVP.
"""
from __future__ import annotations

import os
import time
from typing import Any

import httpx

from aliases import PROVIDERS


def get_provider_config(provider_id: str) -> dict | None:
    for p in PROVIDERS:
        if p["id"] == provider_id:
            return p
    return None


def provider_status(provider_id: str) -> dict:
    cfg = get_provider_config(provider_id)
    if not cfg:
        return {
            "id": provider_id,
            "name": provider_id,
            "configured": False,
            "active": False,
            "adapter": "unknown",
            "env_var": None,
        }
    key = os.environ.get(cfg["env_var"], "").strip()
    return {
        "id": cfg["id"],
        "name": cfg["name"],
        "configured": bool(key),
        "active": bool(key) and cfg["adapter"] == "openai_compatible",
        "adapter": cfg["adapter"],
        "env_var": cfg["env_var"],
    }


def all_provider_status() -> list[dict]:
    return [provider_status(p["id"]) for p in PROVIDERS]


class ProviderError(Exception):
    def __init__(self, message: str, code: str | None = None, retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.code = code
        self.retryable = retryable


async def call_provider(
    provider_id: str,
    provider_model: str,
    messages: list[dict],
    temperature: float | None,
    max_tokens: int | None,
    timeout_seconds: int,
) -> tuple[dict, int]:
    """Call provider chat completions. Returns (response_json, latency_ms).

    Raises ProviderError on any failure (network, http 4xx/5xx, unconfigured).
    """
    cfg = get_provider_config(provider_id)
    if not cfg:
        raise ProviderError(
            f"Unknown provider '{provider_id}'.",
            code="unknown_provider",
            retryable=False,
        )
    if cfg["adapter"] != "openai_compatible":
        raise ProviderError(
            f"Adapter '{cfg['adapter']}' not implemented in MVP.",
            code="adapter_not_implemented",
            retryable=False,
        )
    api_key = os.environ.get(cfg["env_var"], "").strip()
    if not api_key:
        raise ProviderError(
            f"Provider '{provider_id}' is not configured.",
            code="provider_unconfigured",
            retryable=True,
        )

    url = f"{cfg['base_url'].rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    # OpenRouter requires HTTP-Referer/X-Title (recommended)
    if provider_id == "openrouter":
        headers["HTTP-Referer"] = os.environ.get(
            "OPENROUTER_REFERER", "https://ai-api-gateway.local"
        )
        headers["X-Title"] = os.environ.get("OPENROUTER_TITLE", "AI API Gateway")

    body: dict[str, Any] = {
        "model": provider_model,
        "messages": messages,
        "stream": False,
    }
    if temperature is not None:
        body["temperature"] = temperature
    if max_tokens is not None:
        body["max_tokens"] = max_tokens

    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.post(url, headers=headers, json=body)
    except httpx.TimeoutException:
        raise ProviderError(
            "Provider request timed out.", code="provider_timeout", retryable=True
        )
    except httpx.HTTPError as exc:
        raise ProviderError(
            f"Provider connection failed: {exc.__class__.__name__}",
            code="provider_connection_failed",
            retryable=True,
        )
    latency_ms = int((time.perf_counter() - start) * 1000)

    if resp.status_code >= 400:
        # Try to extract a safe message but never leak provider secrets/HTML.
        try:
            data = resp.json()
            msg = (
                (data.get("error") or {}).get("message")
                if isinstance(data, dict)
                else None
            ) or f"Provider returned HTTP {resp.status_code}."
        except Exception:
            msg = f"Provider returned HTTP {resp.status_code}."
        retryable = resp.status_code >= 500 or resp.status_code == 429
        raise ProviderError(msg, code=f"http_{resp.status_code}", retryable=retryable)

    try:
        return resp.json(), latency_ms
    except Exception:
        raise ProviderError(
            "Provider returned non-JSON response.",
            code="provider_bad_response",
            retryable=True,
        )
