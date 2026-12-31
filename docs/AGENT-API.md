# Townlight Station Agent API & Discovery Guide

Townlight Station implements the [ForkCommons Agent-Ready Standard v1.0](https://github.com/forkcommons/.github/blob/main/docs/AGENT-READY-STANDARD.md).

- **Packaged `0.4.4` (Windows 1.13.0.3 MSI):** Level 1. Townlight Station 0.4.4 ships inside the signed Townlight for Windows 1.13.0.3 MSI; there is no standalone Station installer or release. The MSI bundles Townlight Core `1.3.0.dev4` and exposes only the existing `/health` probe for automation; the packaged `0.4.4` artifacts predate the Agent-Ready discovery, policy, and MCP files, so `install-manifest.json` declares `agent_readiness_level: 1`. The MSI signature note in `install-manifest.json` records this tagged truth.
- **Unreleased `main` (Townlight Station 0.4.4 + Townlight Core 1.3.0.dev6):** Level 3. Adds runtime discovery endpoints (`/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`), operator-managed public-agent policy and rate limits, scoped delegated Bearer tokens, the `POST /api/v1/agent/mcp` JSON-RPC endpoint, the persisted agent audit log, and human-only gates around every staff, operator, and API-docs route. `install-manifest.json` declares `unreleased_main_level: 3`.

> **Operator control surface status on unreleased `main`:** The Level 3 operator controls are exposed as authenticated operator API routes (`/api/v1/agent/policy`, `/api/v1/agent/tokens`, `DELETE /api/v1/agent/tokens/{id}`, `/api/v1/agent/audit`) secured by the staff-key contract (`X-Townlight-Station-Staff-Key` matching `TOWNLIGHT_STATION_STAFF_API_KEY` plus `X-Townlight-Station-Role: staff`; unconfigured staff key returns `503`, wrong role or missing/invalid staff key returns `403`). A dedicated Agent Access UI panel or CLI command is pending; the API routes are the complete control surface today.

## Default Operator Policy

| Control | Default | Environment Variable | Invalid/Typo Behavior |
| :--- | :--- | :--- | :--- |
| Public live-agent read access (`ai-input`) | **ON** (`true`) | `TOWNLIGHT_STATION_PUBLIC_AGENTS_ENABLED` | Fails closed to `false` (warning logged) |
| AI model training crawlers (`ai-train`) | **OFF** (`false`) | `TOWNLIGHT_STATION_AI_TRAINING_ALLOWED` | Fails closed to `false` (warning logged) |
| Delegated operator agents (Bearer + MCP) | **OFF** (`false`) | `TOWNLIGHT_STATION_DELEGATED_AGENTS_ENABLED` | Fails closed to `false` (warning logged) |
| Public/MCP rate limit (per client IP or token/min) | `60` (`1..=600`) | `TOWNLIGHT_STATION_AGENT_RATE_LIMIT_PER_MINUTE` | Falls back to `60` (warning logged) |
| Agent Access sidecar path | Platform default (see below) | `TOWNLIGHT_STATION_AGENT_ACCESS_PATH` | Overrides profile/testing defaults |

The sidecar path resolves in this order: `TOWNLIGHT_STATION_AGENT_ACCESS_PATH`, `TOWNLIGHT_PROFILE_ROOT/agent-access/townlight-station.json`, a per-process temporary file when `TOWNLIGHT_STATION_TESTING=1`, `%LOCALAPPDATA%\CivicSuite\agent-access\townlight-station.json` on Windows, and `~/.local/state/townlight/agent-access/townlight-station.json` on Linux/macOS. Once the sidecar exists, it wins over environment defaults; change policy through `PUT /api/v1/agent/policy`. The directory that holds the sidecar must be writable by the service account; if the sidecar file cannot be created, the application fails to start. A corrupt sidecar is quarantined (`*.corrupt.<timestamp>`) and fails closed (`public_agents_enabled=false`, `delegated_agents_enabled=false`, `ai_training_allowed=false`).

Behind a reverse proxy, start the app with uvicorn `--proxy-headers --forwarded-allow-ips=<gateway IP>` (never `*`) so per-client rate limits use the real client address; an untrusted proxy header is ignored and all visitors share one bucket.

## Runtime Discovery Endpoints (unreleased `main`)

| Method & Path | Purpose |
| :--- | :--- |
| `GET /health` | JSON liveness probe; always available (the packaged MSI 1.13.0.3 `/health` returns only a minimal readiness payload) |
| `GET /robots.txt` | Crawler rules with `Content-Signal` matching active policy and `Allow` before `Disallow`; always available. Allows `/api/v1/public/`, `/health`, `/llms.txt`, and `/v1/public/playback/`, then disallows `/` (the operator console and every staff route) and `/api/v1/agent/` |
| `GET /llms.txt` | Plain-Markdown overview, public routes, operator controls, and human-only gates (`403 public_agents_disabled` when off) |
| `GET /api/v1/public/openapi.json` | Filtered OpenAPI 3.1 schema containing only public GET routes, with security schemes and requirements stripped (`403` when off) |

## Public Routes (enforced by public-agent policy and rate limit)

| Method & Path | Purpose |
| :--- | :--- |
| `GET /health` | Dependency/version health JSON (exempt from the public rate limit and OFF switch) |
| `GET /v1/public/playback/{identity}` | Public read-only playback metadata for a published recording identity |
| `GET /v1/public/playback/{identity}/captions` | Public read-only WebVTT captions for a published recording identity |
| `GET /v1/public/playback/{identity}/program` | Public read-only program metadata for a published recording identity |

The public OpenAPI schema at `/api/v1/public/openapi.json` contains only the GET public routes (`/health`, `/v1/public/playback/{identity}`, `/v1/public/playback/{identity}/captions`, `/v1/public/playback/{identity}/program`).

The operator console (`/`), its static assets (`/operator.js`, `/operator.css`), and every staff route — `/v1/identity`, `/v1/recordings` (capture, list, detail, content, retry, stop, YouTube handoff), `/v1/live-sources`, `/v1/civiccast-feeds`, `/v1/youtube-uploads` (list and retry), `/v1/schedules` (create, list, cancel), `/v1/playouts` (create, list, detail, approve, publish), `/v1/on-air` (status, live override, return to schedule), `/v1/operator-ticket`, and `/operator/*` (session, logout, renew, devices, input-test, storage, catalog, meeting context, imported recordings, handoff) — are excluded from the public OpenAPI schema, the public routes list in `/llms.txt`, `/robots.txt` allow rules, the public-agent OFF switch, and the public rate limit. They require the current Townlight staff session (`X-Townlight-Session`) or a same-origin operator session, and agent Bearer tokens are blocked on all of them.

All public routes and discovery share one per-client sliding-window rate limit (`TOWNLIGHT_STATION_AGENT_RATE_LIMIT_PER_MINUTE`, default `60` per minute) across `/llms.txt`, `/api/v1/public/openapi.json`, and the three `/v1/public/playback/{identity}` routes. Exceeding it returns HTTP `429 Too Many Requests` with a `Retry-After` header and `{"error":{"code":"public_rate_limited",...}}`. `/health` and `/robots.txt` are exempt from the public rate limit. The public rate limit is enforced per process in memory; with N server workers, a client can receive up to N times the configured limit.

Turning public agent access off (`public_agents_enabled=false`) returns HTTP `403` with `{"error":{"code":"public_agents_disabled",...}}` on `/llms.txt`, `/api/v1/public/openapi.json`, and the three `/v1/public/playback/{identity}` routes. Because those are shared public routes, this also blocks human visitors on them until public access is turned back on; `/health`, `/robots.txt`, the operator console, and the staff `/v1/*` routes remain available.

## Level 3 Delegated Agent Access (Operator-Controlled, Default Off)

1. An authenticated human operator enables delegated access with `PUT /api/v1/agent/policy` (`{"delegated_agents_enabled": true}`).
2. The operator mints a scoped token with `POST /api/v1/agent/tokens` (`{"name": "...", "scopes": ["read"]}`, optional `ttl_seconds`). The plaintext `tl_agent_<id>.<secret>` token is returned once; only its SHA-256 hash is persisted.
3. The agent calls `POST /api/v1/agent/mcp` with `Authorization: Bearer tl_agent_...` using JSON-RPC 2.0 (`initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`).

Available MCP tools (all require the `read` scope):

| Tool | Description |
| :--- | :--- |
| `station_health` | Return Townlight Station health status and version (`{"status":"ok","service":"townlight-station","version":"0.4.4","townlight_core_version":"1.3.0.dev6"}`). |

Every authenticated MCP call is recorded in the bounded persisted audit log (`GET /api/v1/agent/audit`) with `token_id`, `token_name`, `method`, `path_or_tool`, `outcome`, and `status_code`. `ping` calls update in-memory counters only and never evict tool-read audit entries. Revoking a token with `DELETE /api/v1/agent/tokens/{id}` immediately rejects further calls with `401 agent_token_revoked`.

## Human-Only Gates

The following routes are blocked for delegated `tl_agent_...` Bearer tokens with `403` (`This operation requires a human operator session.`), even when delegated access is enabled:

- Operator console and static assets (`/`, `/operator.js`, `/operator.css`) and operator screen routes (`/operator/session`, `/operator/logout`, `/operator/renew`, `/operator/devices`, `/operator/input-test`, `/operator/input-test/content`, `/operator/storage`, `/operator/catalog`, `/operator/meeting/{identity}`, `/operator/meeting/{identity}/imported-recordings`, `/operator/handoff`): agent tokens blocked; require the current Townlight staff session or a same-origin operator session.
- Station staff API routes (`/v1/identity`, `/v1/recordings`, `/v1/recordings/{identity}`, `/v1/recordings/{identity}/content`, `/v1/recordings/{identity}/retry`, `/v1/recordings/{identity}/stop`, `/v1/recordings/{identity}/youtube`, `/v1/live-sources`, `/v1/civiccast-feeds`, `/v1/youtube-uploads`, `/v1/youtube-uploads/{identity}/retry`, `/v1/schedules`, `/v1/schedules/{identity}/cancel`, `/v1/playouts`, `/v1/playouts/{identity}`, `/v1/playouts/{identity}/approve`, `/v1/playouts/{identity}/publish`, `/v1/on-air`, `/v1/on-air/live`, `/v1/on-air/return-to-schedule`, `/v1/operator-ticket`): agent tokens blocked; recording capture, scheduling, playout, publication, and policy changes require an authenticated human operator session.
- Agent Access policy, token, and audit administration (`/api/v1/agent/policy`, `/api/v1/agent/tokens`, `/api/v1/agent/audit`); requires the `X-Townlight-Station-Staff-Key` staff key (`TOWNLIGHT_STATION_STAFF_API_KEY`) with `X-Townlight-Station-Role: staff`
- API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`); agent tokens blocked. The filtered public schema is `/api/v1/public/openapi.json`.

Discovery/health paths (`/health`, `/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`), the public playback routes (`/v1/public/playback/{identity}`, `/v1/public/playback/{identity}/captions`, `/v1/public/playback/{identity}/program`), and the MCP endpoint `/api/v1/agent/mcp` remain reachable with an agent Bearer token.

## Verifying Locally

```bash
python <forkcommons-.github>/tools/forkcommons-agent-check/agent_check.py verify-manifest install-manifest.json
python <forkcommons-.github>/tools/forkcommons-agent-check/agent_check.py verify-live http://127.0.0.1:8756 --require-level 2 --public-openapi-path /api/v1/public/openapi.json
```

On Git Bash for Windows, prefix the `verify-live` command with `MSYS_NO_PATHCONV=1` so the `/api/v1/public/openapi.json` path is not rewritten.
