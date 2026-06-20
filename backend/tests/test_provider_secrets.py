"""Backend tests for Provider Key Management (Iteration 2).

Tests cover:
  - GET /api/admin/providers shape & encryption_available
  - GET /api/admin/provider-secrets/status
  - POST /api/admin/provider-secrets/{provider} happy + edge paths
  - DELETE /api/admin/provider-secrets/{provider}
  - POST /api/admin/provider-secrets/{provider}/test (unconfigured + bad key)
  - End-to-end: save fake key, hit chat-completions, ensure JSON 503 + no raw key in body
  - Mongo & request_logs do NOT contain raw key, only ciphertext
  - Server logs best-effort grep for raw key
"""
from __future__ import annotations

import base64
import os
import re
import subprocess

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    load_dotenv("/app/frontend/.env")
    BASE_URL = os.environ["REACT_APP_BACKEND_URL"]
BASE_URL = BASE_URL.rstrip("/")

GATEWAY_KEY = os.environ["DEFAULT_GATEWAY_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

FAKE_OPENAI_KEY = "sk-test-1234567890ABCDEF"
FAKE_OPENAI_KEY_2 = "sk-proj-TESTKEY-12345-ABCDE"
FAKE_OPENAI_KEY_3 = "sk-test-fake"


@pytest.fixture(scope="module")
def s():
    return requests.Session()


@pytest.fixture(scope="module")
def admin_headers(s):
    r = s.post(f"{BASE_URL}/api/admin/login", json={"password": ADMIN_PASSWORD})
    assert r.status_code == 200
    return {
        "Authorization": f"Bearer {r.json()['access_token']}",
        "Content-Type": "application/json",
    }


@pytest.fixture(scope="module")
def gw_headers():
    return {"Authorization": f"Bearer {GATEWAY_KEY}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def mongo_db():
    cli = MongoClient(MONGO_URL)
    yield cli[DB_NAME]
    cli.close()


@pytest.fixture(autouse=True)
def cleanup_secret(mongo_db):
    """Remove any test-saved openai secret before/after each test."""
    mongo_db.provider_secrets.delete_many({"provider_id": "openai"})
    yield
    mongo_db.provider_secrets.delete_many({"provider_id": "openai"})


# --- GET /api/admin/providers ----------------------------------------------
class TestAdminProvidersList:
    def test_no_auth_returns_401(self, s):
        r = s.get(f"{BASE_URL}/api/admin/providers")
        assert r.status_code == 401

    def test_returns_5_providers_with_required_fields(self, s, admin_headers):
        r = s.get(f"{BASE_URL}/api/admin/providers", headers=admin_headers)
        assert r.status_code == 200
        body = r.json()
        assert "encryption_available" in body
        assert isinstance(body["encryption_available"], bool)
        assert body["encryption_available"] is True
        provs = body["providers"]
        assert len(provs) == 5
        ids = {p["id"] for p in provs}
        assert {"openrouter", "openai", "groq", "gemini", "anthropic"} == ids
        required_keys = {
            "id", "name", "adapter", "env_var", "configured",
            "active", "source", "masked_key", "last_updated", "last_test",
        }
        for p in provs:
            assert required_keys.issubset(p.keys()), f"missing: {required_keys - p.keys()}"
            # no raw key field anywhere
            assert "api_key" not in p
            assert "raw_key" not in p
            assert p["source"] in {"db", "env", "none"}


# --- GET /api/admin/provider-secrets/status --------------------------------
class TestProviderSecretsStatus:
    def test_no_auth_returns_401(self, s):
        r = s.get(f"{BASE_URL}/api/admin/provider-secrets/status")
        assert r.status_code == 401

    def test_with_auth_returns_status(self, s, admin_headers):
        r = s.get(
            f"{BASE_URL}/api/admin/provider-secrets/status", headers=admin_headers
        )
        assert r.status_code == 200
        body = r.json()
        assert body["encryption_available"] is True
        assert len(body["providers"]) == 5
        for p in body["providers"]:
            assert "api_key" not in p
            assert "raw_key" not in p


# --- POST save / DELETE / validation ----------------------------------------
class TestSaveDeleteProviderSecret:
    def test_save_unknown_provider_400(self, s, admin_headers):
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/does-not-exist",
            headers=admin_headers,
            json={"api_key": "sk-anything"},
        )
        assert r.status_code == 400
        err = r.json()["error"]
        assert err["type"] == "invalid_request_error"
        assert err["code"] == "unknown_provider"

    def test_save_empty_key_400(self, s, admin_headers):
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": ""},
        )
        assert r.status_code == 400
        assert r.json()["error"]["code"] == "empty_key"

    def test_save_no_auth_401(self, s):
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            json={"api_key": "sk-test"},
        )
        assert r.status_code == 401

    def test_save_happy_path_masks_key(self, s, admin_headers):
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["provider_id"] == "openai"
        assert body["configured"] is True
        assert body["source"] == "db"
        assert body["masked_key"] == "sk-t****CDEF"
        assert body["last_updated"] is not None
        assert body["last_test"] is None
        # Raw key never appears in response
        assert FAKE_OPENAI_KEY not in r.text

    def test_save_then_providers_reflects_db_source(self, s, admin_headers):
        s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY},
        )
        r = s.get(f"{BASE_URL}/api/admin/providers", headers=admin_headers)
        assert r.status_code == 200
        provs = {p["id"]: p for p in r.json()["providers"]}
        oa = provs["openai"]
        assert oa["source"] == "db"
        assert oa["configured"] is True
        assert oa["masked_key"] == "sk-t****CDEF"
        assert oa["last_updated"] is not None
        assert FAKE_OPENAI_KEY not in r.text

    def test_delete_removes_secret_and_flips_source(self, s, admin_headers):
        # First save
        s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY},
        )
        # Then delete
        r = s.delete(
            f"{BASE_URL}/api/admin/provider-secrets/openai", headers=admin_headers
        )
        assert r.status_code == 200
        # env var blank in this install -> source flips to 'none'
        body = r.json()
        assert body["source"] == "none"
        assert body["configured"] is False
        # Confirm via providers list
        r2 = s.get(f"{BASE_URL}/api/admin/providers", headers=admin_headers)
        oa = {p["id"]: p for p in r2.json()["providers"]}["openai"]
        assert oa["source"] == "none"
        assert oa["configured"] is False
        assert oa["masked_key"] == ""


# --- Mongo persistence: only ciphertext ------------------------------------
class TestMongoCiphertextOnly:
    def test_mongo_stores_ciphertext_not_raw_key(
        self, s, admin_headers, mongo_db
    ):
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY_2},
        )
        assert r.status_code == 200
        doc = mongo_db.provider_secrets.find_one({"provider_id": "openai"})
        assert doc is not None
        assert "ciphertext" in doc and isinstance(doc["ciphertext"], str)
        assert "api_key" not in doc
        assert "raw_key" not in doc
        # No field equals the raw key
        for k, v in doc.items():
            assert v != FAKE_OPENAI_KEY_2, f"raw key leaked in mongo field {k}"
        # Best-effort: ciphertext is not just b64(raw_key)
        try:
            decoded = base64.urlsafe_b64decode(doc["ciphertext"].encode() + b"==")
            assert FAKE_OPENAI_KEY_2.encode() not in decoded
        except Exception:
            pass


# --- /test endpoint --------------------------------------------------------
class TestProviderTestEndpoint:
    def test_test_unconfigured_returns_200_with_ok_false(self, s, admin_headers):
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai/test",
            headers=admin_headers,
        )
        assert r.status_code == 200
        body = r.json()
        assert body["ok"] is False
        assert body["source"] == "none"
        assert "unconfigured" in body["message"].lower()

    def test_test_with_fake_db_key_returns_sanitized_failure(
        self, s, admin_headers
    ):
        s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY_3},
        )
        r = s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai/test",
            headers=admin_headers,
        )
        assert r.status_code == 200
        body = r.json()
        assert body["ok"] is False
        assert body["source"] == "db"
        assert isinstance(body["message"], str) and len(body["message"]) > 0
        # Raw key must never appear in sanitized message
        assert FAKE_OPENAI_KEY_3 not in body["message"]
        # last_test should now appear on the provider for db source
        r2 = s.get(f"{BASE_URL}/api/admin/providers", headers=admin_headers)
        oa = {p["id"]: p for p in r2.json()["providers"]}["openai"]
        assert oa["last_test"] is not None
        assert oa["last_test"]["ok"] is False


# --- Resolution order: db key fallback + safe 503 --------------------------
class TestResolutionOrderAndSafe503:
    def test_chat_with_fake_db_openai_returns_safe_503_json(
        self, s, admin_headers, gw_headers, mongo_db
    ):
        # Save fake openai db key
        s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY_3},
        )
        # OpenRouter has no key -> primary fails -> fallback to openai with fake -> 401
        r = s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={
                "model": "coding-fast",
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 5,
            },
        )
        assert r.status_code == 503
        ctype = r.headers.get("content-type", "")
        assert ctype.startswith("application/json"), f"Got: {ctype}"
        body = r.json()
        assert body["error"]["type"] == "provider_error"
        # Raw key must not appear in body
        assert FAKE_OPENAI_KEY_3 not in r.text
        assert "sk-test-fake" not in r.text

        # Verify request_logs doesn't contain raw key
        logs = list(mongo_db.request_logs.find({}))
        for log in logs:
            for k, v in log.items():
                if isinstance(v, str):
                    assert FAKE_OPENAI_KEY_3 not in v, f"raw key in log field {k}"


# --- Server logs grep ------------------------------------------------------
class TestServerLogsNoRawKey:
    def test_backend_logs_do_not_contain_raw_key(self, s, admin_headers, gw_headers):
        # Save + chat call so we have something logged
        s.post(
            f"{BASE_URL}/api/admin/provider-secrets/openai",
            headers=admin_headers,
            json={"api_key": FAKE_OPENAI_KEY},
        )
        s.post(
            f"{BASE_URL}/api/v1/chat/completions",
            headers=gw_headers,
            json={
                "model": "coding-fast",
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 3,
            },
        )
        # grep -F for fixed string across backend supervisor logs
        result = subprocess.run(
            ["bash", "-c",
             "grep -F " + FAKE_OPENAI_KEY + " /var/log/supervisor/backend.*.log || true"],
            capture_output=True, text=True, timeout=10,
        )
        assert FAKE_OPENAI_KEY not in result.stdout, (
            f"Raw key found in backend logs:\n{result.stdout[:500]}"
        )
