"""Provider adapters.

For MVP we support an OpenAI-compatible adapter that works for OpenAI,
OpenRouter, Groq, and Gemini's OpenAI-compatible endpoint. The Anthropic
native adapter exists as a structure stub only and is not active in MVP.

API keys are now resolved by the caller (services.provider_secrets) so this
module never reads env directly — it just consumes a key string.
"""
from __future__ import annotations

import os
import time
from typing import Any

import httpx

from aliases import PROVIDERS, get_provider_config_static


def get_provider_config(provider_id: str) -> dict | None:
    return get_provider_config_static(provider_id)


class ProviderError(Exception):
    def __init__(self, message: str, code: str | None = None, retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.code = code
        self.retryable = retryable


async def call_provider(
    provider_id: str,
    provider_model: str,
    api_key: str | None,
    messages: list[dict],
    temperature: float | None,
    max_tokens: int | None,
    timeout_seconds: int,
) -> tuple[dict, int]:
    """Call provider chat completions. Returns (response_json, latency_ms)."""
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
        try:
            data = resp.json()
            msg = (
                (data.get("error") or {}).get("message")
                if isinstance(data, dict)
                else None
            ) or f"Provider returned HTTP {resp.status_code}."
        except Exception:
            msg = f"Provider returned HTTP {resp.status_code}."
        # Sanitize — never echo back our api_key even if a provider includes it.
        msg = _scrub(msg, api_key)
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


def _scrub(text: str, secret: str | None) -> str:
    if not text or not secret:
        return text
    return text.replace(secret, "[REDACTED]")


async def test_provider_credentials(
    provider_id: str, api_key: str, timeout_seconds: int = 15
) -> tuple[bool, str]:
    """Lightweight credential check.

    For openai-compatible providers we GET /models — cheap and tells us if the
    key is accepted without spending tokens. Returns (ok, sanitized_message).
    """
    cfg = get_provider_config(provider_id)
    if not cfg:
        return False, "Unknown provider."
    if cfg["adapter"] != "openai_compatible":
        return False, "Test not implemented for this adapter."
    if not api_key:
        return False, "No key provided."

    url = f"{cfg['base_url'].rstrip('/')}/models"
    headers = {"Authorization": f"Bearer {api_key}"}
    if provider_id == "openrouter":
        headers["HTTP-Referer"] = os.environ.get(
            "OPENROUTER_REFERER", "https://ai-api-gateway.local"
        )
        headers["X-Title"] = os.environ.get("OPENROUTER_TITLE", "AI API Gateway")

    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.get(url, headers=headers)
    except httpx.TimeoutException:
        return False, "Provider timed out."
    except httpx.HTTPError as exc:
        return False, f"Connection failed: {exc.__class__.__name__}"

    if resp.status_code == 200:
        return True, "OK"
    if resp.status_code in (401, 403):
        return False, "Provider rejected the key (401/403)."
    if resp.status_code == 429:
        return False, "Rate limited (429) but key reached provider."
    return False, f"Provider returned HTTP {resp.status_code}."
