"""Backend API tests for AI API Gateway.

Covers: health, auth (gateway + admin), models, chat completions size/alias
validation, unconfigured provider 503, admin endpoints, rate limit setting.
"""
from __future__ import annotations

import os
import re

import pytest
import requests
from dotenv import load_dotenv

# Load backend .env to get GATEWAY_KEY and ADMIN_PASSWORD
load_dotenv("/app/backend/.env")

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") if os.environ.get(
    "REACT_APP_BACKEND_URL"
) else None

# Fallback: load from frontend/.env
if not BASE_URL:
    load_dotenv("/app/frontend/.env")
    BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

GATEWAY_KEY = os.environ["DEFAULT_GATEWAY_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]


@pytest.fixture(scope="session")
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    return sess


@pytest.fixture(scope="session")
def gw_headers():
    return {"Authorization": f"Bearer {GATEWAY_KEY}", "Content-Type": "application/json"}


@pytest.fixture(scope="session")
def admin_token(s):
    r = s.post(f"{BASE_URL}/api/admin/login", json={"password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Admin login failed: {r.text}"
    tok = r.json().get("access_token")
    assert tok
    return tok


@pytest.fixture(scope="session")
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}


# --- Health -----------------------------------------------------------------
class TestHealth:
    def test_health_ok(self, s):
        r = s.get(f"{BASE_URL}/api/health")
        assert r.status_code == 200
        d = r.json()
        assert d["status"] == "ok"
        assert d["service"] == "ai-api-gateway"


# --- Gateway key auth on /v1/models ----------------------------------------
class TestModelsAuth:
    def test_no_auth_header_401(self, s):
        r = s.get(f"{BASE_URL}/api/v1/models")
        assert r.status_code == 401
        assert r.headers.get("content-type", "").startswith("application/json")
        body = r.json()
        assert body["error"]["type"] == "authentication_error"

    def test_invalid_key_401(self, s):
        r = s.get(f"{BASE_URL}/api/v1/models",
                  headers={"Authorization": "Bearer bogus"})
        assert r.status_code == 401
        assert r.headers.get("content-type", "").startswith("application/json")
        body = r.json()
        assert body["error"]["type"] == "authentication_error"

    def test_valid_key_returns_four_aliases(self, s, gw_headers):
        r = s.get(f"{BASE_URL}/api/v1/models", headers=gw_headers)
        assert r.status_code == 200
        ids = {m["id"] for m in r.json()["data"]}
        assert {"cheap", "coding-fast", "reasoning", "long-context"}.issubset(ids)


# --- Chat completions validation -------------------------------------------
class TestChatValidation:
    def test_unknown_alias_400(self, s, gw_headers):
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={"model": "does-not-exist",
                  "messages": [{"role": "user", "content": "hi"}]},
        )
        assert r.status_code == 400
        assert r.json()["error"]["type"] == "invalid_request_error"

    def test_empty_messages_400(self, s, gw_headers):
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={"model": "cheap", "messages": []},
        )
        assert r.status_code == 400
        assert r.json()["error"]["type"] == "invalid_request_error"

    def test_too_many_messages_413(self, s, gw_headers):
        msgs = [{"role": "user", "content": "x"} for _ in range(65)]
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={"model": "cheap", "messages": msgs},
        )
        assert r.status_code == 413
        assert r.json()["error"]["type"] == "invalid_request_error"

    def test_too_large_content_413(self, s, gw_headers):
        msgs = [{"role": "user", "content": "x" * 24001}]
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={"model": "cheap", "messages": msgs},
        )
        assert r.status_code == 413
        assert r.json()["error"]["type"] == "invalid_request_error"


# --- Unconfigured provider -> 503 JSON -------------------------------------
class TestUnconfiguredProvider:
    def test_returns_503_json(self, s, gw_headers):
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={"model": "cheap",
                  "messages": [{"role": "user", "content": "hi"}],
                  "max_tokens": 10},
        )
        assert r.status_code == 503
        assert r.headers.get("content-type", "").startswith("application/json")
        body = r.json()
        assert body["error"]["type"] == "provider_error"

    def test_stream_true_does_not_500(self, s, gw_headers):
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={"model": "cheap",
                  "messages": [{"role": "user", "content": "hi"}],
                  "stream": True},
        )
        assert r.status_code in (200, 503)
        assert r.headers.get("content-type", "").startswith("application/json")


# --- Admin auth -------------------------------------------------------------
class TestAdminAuth:
    def test_wrong_password_401(self, s):
        r = s.post(f"{BASE_URL}/api/admin/login", json={"password": "WRONG"})
        assert r.status_code == 401

    def test_correct_password_returns_token(self, s):
        r = s.post(f"{BASE_URL}/api/admin/login",
                   json={"password": ADMIN_PASSWORD})
        assert r.status_code == 200
        assert "access_token" in r.json()

    def test_me_with_token(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/me", headers=admin_headers)
        assert r.status_code == 200
        assert r.json()["role"] == "admin"

    def test_admin_endpoints_require_auth(self, s):
        for p in ["/api/admin/me", "/api/admin/usage", "/api/admin/logs",
                  "/api/admin/providers", "/api/admin/aliases",
                  "/api/admin/settings"]:
            r = s.get(f"{BASE_URL}{p}")
            assert r.status_code == 401, f"{p} should be 401, got {r.status_code}"


# --- Admin endpoints --------------------------------------------------------
class TestAdminEndpoints:
    def test_usage_shape(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/usage", headers=admin_headers)
        assert r.status_code == 200
        d = r.json()
        for k in ["total_requests", "success_rate", "avg_latency_ms",
                  "fallback_used", "by_alias"]:
            assert k in d, f"missing key {k}"
        assert isinstance(d["by_alias"], list)

    def test_logs_paginated_and_masked(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/logs?limit=5", headers=admin_headers)
        assert r.status_code == 200
        d = r.json()
        assert "total" in d and "items" in d
        for it in d["items"]:
            assert it.get("gateway_key_id", "").startswith("gwk_")
            assert GATEWAY_KEY not in str(it)

    def test_providers_list(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/providers", headers=admin_headers)
        assert r.status_code == 200
        provs = r.json()["providers"]
        ids = {p["id"] for p in provs}
        assert {"openrouter", "openai", "groq", "gemini", "anthropic"}.issubset(ids)
        for p in provs:
            assert p["configured"] is False
            # No raw key strings leaked
            assert "api_key" not in p
            assert "key" not in p or p.get("key", None) is None

    def test_aliases_list(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/aliases", headers=admin_headers)
        assert r.status_code == 200
        aliases = r.json()["aliases"]
        ids = {a["alias"] for a in aliases}
        assert {"cheap", "coding-fast", "reasoning", "long-context"} == ids
        for a in aliases:
            assert "provider_model" in a
            assert "fallback_provider" in a
            assert "fallback_model" in a
            assert "enabled" in a

    def test_settings_shape_and_masked_key(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/settings", headers=admin_headers)
        assert r.status_code == 200
        d = r.json()
        for k in ["rate_limit_per_minute", "max_messages_per_request",
                  "max_total_chars", "provider_timeout_seconds",
                  "default_gateway_key_masked"]:
            assert k in d
        masked = d["default_gateway_key_masked"]
        assert masked
        assert GATEWAY_KEY not in masked
        assert "****" in masked
        assert d["rate_limit_per_minute"] == 60
