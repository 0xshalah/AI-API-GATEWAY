#!/usr/bin/env python3
"""Smoke test for AI API Gateway.

Verifies:
  * /api/health
  * invalid gateway key is rejected
  * /api/v1/models works with a valid gateway key
  * invalid model alias is rejected
  * unconfigured provider returns safe JSON provider_error (not HTML)
  * a log row is created for chat-completions calls
  * /api/admin/login works and /api/admin/logs is reachable

Usage:
  BASE_URL=http://localhost:8001 \
  GATEWAY_KEY=gw_live_... \
  ADMIN_PASSWORD=... \
  python3 scripts/smoke_test.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import httpx

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8001").rstrip("/")
GATEWAY_KEY = os.environ.get("GATEWAY_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

OK = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"

passed = 0
failed = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    print(f"  {OK if ok else FAIL}  {label}{(' — ' + detail) if detail else ''}")
    if ok:
        passed += 1
    else:
        failed += 1


def main() -> int:
    print(f"Smoke test against {BASE_URL}")
    if not GATEWAY_KEY:
        print("ERROR: GATEWAY_KEY env var is required")
        return 2
    if not ADMIN_PASSWORD:
        print("ERROR: ADMIN_PASSWORD env var is required")
        return 2

    c = httpx.Client(timeout=20)

    # 1. Health
    r = c.get(f"{BASE_URL}/api/health")
    check("/api/health responds 200", r.status_code == 200,
          f"status={r.status_code}")
    try:
        check("/api/health JSON body ok", r.json().get("status") == "ok")
    except Exception:
        check("/api/health JSON body ok", False)

    # 2. /v1/models with invalid key rejected
    r = c.get(
        f"{BASE_URL}/api/v1/models",
        headers={"Authorization": "Bearer not-a-real-key"},
    )
    check(
        "Invalid gateway key rejected (401)",
        r.status_code == 401,
        f"status={r.status_code}",
    )
    try:
        body = r.json()
        check(
            "Error body shape is JSON {error:{message,type}}",
            isinstance(body, dict)
            and "error" in body
            and body["error"].get("type") == "authentication_error",
        )
    except Exception:
        check("Error body shape valid", False, "non-JSON body")

    # 3. /v1/models with valid key
    r = c.get(
        f"{BASE_URL}/api/v1/models",
        headers={"Authorization": f"Bearer {GATEWAY_KEY}"},
    )
    check(
        "/api/v1/models with valid key returns 200",
        r.status_code == 200,
        f"status={r.status_code}",
    )
    try:
        body = r.json()
        ids = {m["id"] for m in body.get("data", [])}
        check(
            "/api/v1/models returns alias list",
            {"cheap", "coding-fast", "reasoning", "long-context"}.issubset(ids),
            f"got={sorted(ids)}",
        )
    except Exception:
        check("/api/v1/models JSON shape", False)

    # 4. Invalid model alias rejected
    r = c.post(
        f"{BASE_URL}/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GATEWAY_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "does-not-exist",
            "messages": [{"role": "user", "content": "hi"}],
        },
    )
    check(
        "Invalid model alias rejected (400)",
        r.status_code == 400,
        f"status={r.status_code}",
    )
    try:
        body = r.json()
        check(
            "Invalid alias error body is JSON",
            body.get("error", {}).get("type") == "invalid_request_error",
        )
    except Exception:
        check("Invalid alias error body is JSON", False)

    # 5. Unconfigured provider returns safe JSON 503
    r = c.post(
        f"{BASE_URL}/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GATEWAY_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "coding-fast",
            "messages": [{"role": "user", "content": "Reply OK only."}],
            "max_tokens": 20,
        },
    )
    check(
        "Unconfigured provider returns 503 (not 502)",
        r.status_code == 503,
        f"status={r.status_code}",
    )
    check(
        "Provider error body is JSON, not HTML",
        r.headers.get("content-type", "").startswith("application/json"),
        r.headers.get("content-type", ""),
    )
    try:
        body = r.json()
        check(
            "Provider error body shape ok",
            body.get("error", {}).get("type") == "provider_error",
        )
    except Exception:
        check("Provider error body shape ok", False)

    # 6. Admin login
    r = c.post(
        f"{BASE_URL}/api/admin/login", json={"password": ADMIN_PASSWORD}
    )
    check("Admin login (200)", r.status_code == 200, f"status={r.status_code}")
    admin_token = ""
    try:
        admin_token = r.json().get("access_token", "")
    except Exception:
        pass
    check("Admin token issued", bool(admin_token))

    # 7. Wrong admin password rejected
    r = c.post(
        f"{BASE_URL}/api/admin/login", json={"password": "wrong"}
    )
    check("Wrong admin password rejected (401)", r.status_code == 401)

    # 8. Admin logs reachable + recent log written
    time.sleep(0.5)  # give the writer a beat
    r = c.get(
        f"{BASE_URL}/api/admin/logs?limit=5",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    check("/api/admin/logs reachable", r.status_code == 200,
          f"status={r.status_code}")
    try:
        items = r.json().get("items", [])
        check("Request log was created", len(items) >= 1)
        if items:
            first = items[0]
            check(
                "Log has masked key id (no raw key)",
                first.get("gateway_key_id", "").startswith("gwk_")
                and GATEWAY_KEY not in json.dumps(first),
            )
    except Exception:
        check("Log row shape valid", False)

    print()
    print(f"{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
