# AI API Gateway — PRD & Build Memory

## Original problem statement (verbatim)

Rebuild the AI API Gateway MVP from scratch in a new Emergent account. Use the attached PRD.md, DESIGN.md, and previous handoff summary as the source of truth. Do not assume any old code exists. Generate new secure random ADMIN_PASSWORD and DEFAULT_GATEWAY_KEY. Leave provider API keys blank (unconfigured-provider mode). External provider failure must return HTTP 503 JSON (not 502, never HTML) to avoid Cloudflare/preview ingress wrapping.

User-confirmed design choices:
- JWT-based admin auth using ADMIN_PASSWORD from .env (single admin, no DB user).
- React + Tailwind (not Next.js).
- /login entry → protected dashboard routes (Overview / Logs / Providers / Aliases / API Docs / Settings).
- stream parameter accepted but safely downgraded to non-streaming (documented in API docs + README).
- Provider routing: all four aliases primary=openrouter → fallback=openai. Gemini / Anthropic / Groq surfaced as provider entries but only openai-compatible adapter is active.

## Architecture

- **Backend**: FastAPI + Motor (MongoDB async) + httpx + PyJWT. All routes prefixed with `/api`.
- **Frontend**: React 19 + React Router 7 + Tailwind. Auth via localStorage JWT (`gw_admin_token`).
- **Database**: MongoDB (`ai_api_gateway`). Collections: `request_logs`, `model_aliases`.
- **Design system**: Pure black canvas, Instrument Serif headlines, Geist Mono code wells, hairline borders. Follows DESIGN.md.

## Endpoints

| Path | Auth | Notes |
|---|---|---|
| `GET /api/health` | none | liveness |
| `GET /api/v1/models` | gateway-key | OpenAI-style alias list |
| `POST /api/v1/chat/completions` | gateway-key | OpenAI-compatible; rate-limited |
| `POST /api/admin/login` | password body | issues HS256 JWT (24h) |
| `GET /api/admin/me` | admin JWT | session check |
| `GET /api/admin/usage` | admin JWT | aggregate stats + by_alias |
| `GET /api/admin/logs` | admin JWT | paginated, filterable |
| `GET /api/admin/providers` | admin JWT | configured/active per provider |
| `GET /api/admin/aliases` | admin JWT | routing table |
| `GET /api/admin/settings` | admin JWT | limits + masked default key |

## Security guarantees (verified)

- Provider API keys read from `backend/.env` only, never logged, never sent to frontend.
- Gateway keys: constant-time compare; log stores only `gwk_<sha256[:12]>` id.
- Admin password verified with `hmac.compare_digest`.
- Error responses are JSON-only, no stack traces, no secrets.
- Provider failures return **HTTP 503** with JSON `provider_error` (avoids ingress HTML wrap).

## What's been implemented (Jan 2026)

### Iteration 1 (Initial MVP)
- [x] FastAPI backend with all PRD endpoints
- [x] Bearer gateway-key auth (default key generated, masked in logs)
- [x] JWT admin auth (ADMIN_PASSWORD-based)
- [x] OpenAI-compatible adapter (openrouter, openai, groq, gemini OpenAI-compatible endpoint)
- [x] Anthropic adapter structural stub (not active)
- [x] Model alias resolution + primary/fallback routing
- [x] In-memory per-key sliding-window rate limiter (60/min)
- [x] Request-size validation (64 msgs / 24k chars)
- [x] Mongo seeding of default aliases on startup
- [x] Request logging with masked key id + token usage + fallback tracking
- [x] React dashboard: Login + Overview + Logs (drawer + filters + pagination) + Providers + Aliases + API Docs + Settings
- [x] DESIGN.md aesthetic
- [x] Smoke test 17/17, pytest 19/19, frontend e2e 16/16

### Iteration 2 (Provider Key Management — Jan 2026)
- [x] `KEY_ENCRYPTION_SECRET` env var + Fernet encryption (services/secrets_crypto.py)
- [x] `provider_secrets` MongoDB collection storing only ciphertext + updated_at
- [x] Key resolution order: db → env → unconfigured
- [x] Endpoints: `GET /admin/provider-secrets/status`, `POST /admin/provider-secrets/{id}`, `DELETE /admin/provider-secrets/{id}`, `POST /admin/provider-secrets/{id}/test`
- [x] `/admin/providers` now returns merged db+env state with masked_key, source, last_updated, last_test
- [x] Frontend: ConfigureKeyModal with password-type input + eye toggle, Save / Test / Delete (2-click confirm)
- [x] Settings page shows encryption_status pill
- [x] API Docs has new "Configuring provider keys" section with KEY_ENCRYPTION_SECRET backup warning
- [x] Safe boot when KEY_ENCRYPTION_SECRET missing: encryption-banner warning, save endpoints return 400 encryption_unavailable
- [x] Raw key never returned from API, never in DOM/localStorage, never in MongoDB, never in supervisor logs
- [x] Provider error messages scrub the api_key before being returned
- [x] Test endpoint hits provider's /models for credential check (cheap, no token spend)
- [x] Pytest 34/34 (19 regression + 15 new), frontend e2e 12/12, smoke 17/17

## Test results

- Backend: **19/19 pytest tests pass** (smoke + comprehensive)
- Frontend: **16/16 Playwright flows verified**
- Smoke script: **17/17 pass**

## Generated credentials (local only)

Stored in `/app/backend/.env` and mirrored in `/app/memory/test_credentials.md`:
- `ADMIN_PASSWORD` — 24-char URL-safe token
- `DEFAULT_GATEWAY_KEY` — `gw_live_<32-char URL-safe token>`
- `JWT_SECRET` — 96-hex (48-byte) random

## Backlog (P2 — not implemented)

- Per-key spending caps + spending tab
- Multi-tenant gateway-key management UI (rotate, revoke, create per-app keys)
- True SSE streaming through the gateway
- Better token estimation when provider doesn't return usage
- Editable model aliases from the UI
- Active Anthropic native adapter (currently structural only)
- Admin RBAC (multiple admins)

## Known limitations

- Single admin password (env-var).
- Single default gateway key (additional keys can be added via `GATEWAY_KEYS` env, comma-separated, but no UI for that yet).
- Rate limiter is in-memory only — does not survive process restart or multi-worker.
- Streaming `stream: true` requests are downgraded to non-streaming.
- All providers unconfigured until at least one `_API_KEY` is added to `backend/.env`.
