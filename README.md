# AI API Gateway

OpenAI-compatible API gateway with model aliasing, provider fallback, request logging, and an admin dashboard. FastAPI + React + MongoDB.

> Provider API keys live only in backend `.env`. The frontend never sees raw keys. The gateway is OpenAI-compatible so any OpenAI SDK can talk to it.

## Stack

- **Backend** — FastAPI, Motor (MongoDB async), httpx, PyJWT, bcrypt
- **Frontend** — React 19, React Router 7, Tailwind, lucide-react, sonner
- **Database** — MongoDB (logs, alias config)

## Quickstart

```bash
# Backend
cd backend
cp .env.example .env       # fill in MONGO_URL, ADMIN_PASSWORD, DEFAULT_GATEWAY_KEY, JWT_SECRET
sudo supervisorctl restart backend

# Frontend
cd frontend
yarn install
sudo supervisorctl restart frontend
```

Generated credentials for local testing live in `/app/memory/test_credentials.md`.

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/health` | none | Service liveness |
| GET | `/api/v1/models` | gateway key | OpenAI-style model list (aliases) |
| POST | `/api/v1/chat/completions` | gateway key | OpenAI-style chat completion (non-stream) |
| POST | `/api/admin/login` | password body | Issue admin JWT |
| GET | `/api/admin/me` | admin JWT | Verify admin session |
| GET | `/api/admin/usage` | admin JWT | Aggregate usage stats |
| GET | `/api/admin/logs` | admin JWT | Paginated request logs |
| GET | `/api/admin/providers` | admin JWT | Provider configured/active status (merged: db + env) |
| GET | `/api/admin/provider-secrets/status` | admin JWT | Masked provider-key state only |
| POST | `/api/admin/provider-secrets/{provider}` | admin JWT | Save/update encrypted provider key |
| DELETE | `/api/admin/provider-secrets/{provider}` | admin JWT | Remove dashboard-stored provider key |
| POST | `/api/admin/provider-secrets/{provider}/test` | admin JWT | Verify the resolved key actually works |
| GET | `/api/admin/aliases` | admin JWT | Model alias routing table |
| GET | `/api/admin/settings` | admin JWT | Limits + masked default gateway key |

### Example: `/v1/chat/completions`

```bash
curl -X POST "$BASE_URL/api/v1/chat/completions" \
  -H "Authorization: Bearer $GATEWAY_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "coding-fast",
    "messages": [{"role":"user","content":"Reply OK only."}],
    "temperature": 0.2,
    "max_tokens": 20,
    "stream": false
  }'
```

### Streaming limitation (MVP)

The endpoint accepts `stream`. Server-sent events are not yet implemented, so when `stream: true` is sent the gateway logs the request and safely returns a complete non-streaming response. True SSE streaming is on the P2 list.

### Error shape (consistent)

```json
{
  "error": {
    "message": "...",
    "type": "authentication_error | rate_limit_error | invalid_request_error | provider_error | internal_server_error",
    "code": "optional_code"
  }
}
```

External provider failures return **HTTP 503** (not 502) to avoid Cloudflare/preview ingress wrapping the JSON body in an HTML error page.

## Model aliases

| Alias | Purpose |
|---|---|
| `cheap` | Small/fast model |
| `coding-fast` | Fast coding-focused model |
| `reasoning` | Stronger reasoning model |
| `long-context` | Long context window |

Default mapping is in `backend/aliases.py` and seeded into Mongo on first start. The dashboard's *Model Aliases* page shows the live routing table.

## Adding provider keys

There are two ways to give the gateway a provider API key. **Resolution order is dashboard-stored first, then `.env`.**

### Option 1 — Dashboard (recommended)

1. Set `KEY_ENCRYPTION_SECRET` in `backend/.env` (generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"`) and restart the backend.
2. Open the **Providers** page in the dashboard.
3. Click **Configure key** on a provider card, paste the API key, save.
4. The key is encrypted with Fernet (AES128-CBC + HMAC-SHA256) and stored in MongoDB under `provider_secrets`. Only the masked version (`sk-or****abcd`) is ever returned.

> ⚠️ **Back up `KEY_ENCRYPTION_SECRET`**. If it is lost, all dashboard-stored provider keys are unrecoverable and must be re-entered.

### Option 2 — backend/.env

1. Edit `backend/.env`, set one or more of:
   `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`.
2. `sudo supervisorctl restart backend`.
3. The Providers page shows the provider as **Configured** with source `env`.

Dashboard-stored keys override `.env` values for the same provider. Use `/api/admin/provider-secrets/{provider}` DELETE to drop the dashboard key and fall back to `.env`.

Until at least one provider is configured the gateway is in **unconfigured-provider mode** — `/v1/chat/completions` returns `503 provider_error` JSON (the safe documented behavior).

## Security

- Provider API keys are read from env only, never logged, never sent to frontend.
- Gateway keys are compared in constant time. Logs store only a `gwk_<sha256[:12]>` id, never the raw key.
- Admin password is verified via constant-time compare against `ADMIN_PASSWORD`.
- Admin JWT signed HS256, 24h TTL.
- Error responses never leak stack traces or environment values.

## Smoke test

```bash
BASE_URL=http://localhost:8001 \
GATEWAY_KEY=$(grep DEFAULT_GATEWAY_KEY backend/.env | cut -d'"' -f2) \
ADMIN_PASSWORD=$(grep ADMIN_PASSWORD backend/.env | cut -d'"' -f2) \
python3 scripts/smoke_test.py
```

## Limitations (MVP)

- No true SSE streaming (downgrades to non-streaming).
- Token counting comes from providers when supplied, otherwise reported as 0 with `usage_source: "unavailable"`.
- Anthropic native adapter is structural only (not active).
- Single admin / single default gateway key. Multi-tenant key management is P2.
- Per-key spending caps are P2.
