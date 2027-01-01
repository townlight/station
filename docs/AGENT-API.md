# Townlight Station Agent API & Discovery Guide

Townlight Station implements the [ForkCommons Agent-Ready Standard v1.0](https://github.com/forkcommons/.github/blob/main/docs/AGENT-READY-STANDARD.md).

- **Packaged `0.4.4` (Windows 1.13.0.3 MSI):** Level 1. Townlight Station 0.4.4 ships inside the signed Townlight for Windows 1.13.0.3 MSI; there is no standalone Station installer or release. The MSI bundles Townlight Core `1.3.0.dev4` and exposes only the existing `/health` probe for automation; the packaged `0.4.4` artifacts predate the Agent-Ready discovery, policy, and MCP files, so `install-manifest.json` declares `agent_readiness_level: 1`. The MSI signature note in `install-manifest.json` records this tagged truth.
- **Unreleased `main` (Townlight Station 0.4.4 + Townlight Core 1.3.0.dev7):** Level 3. Adds runtime discovery endpoints (`/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`), operator-managed public-agent policy and rate limits, scoped delegated Bearer tokens, the `POST /api/v1/agent/mcp` JSON-RPC endpoint, the persisted agent audit log, and human-only gates around every staff and operator API route, with API docs blocked for agent Bearer tokens. `install-manifest.json` declares `unreleased_main_level: 3`.

> **Operator control surface status on unreleased `main`:** The Level 3 operator controls are exposed as authenticated operator API routes (`/api/v1/agent/policy`, `/api/v1/agent/tokens`, `DELETE /api/v1/agent/tokens/{id}`, `/api/v1/agent/audit`) secured by the staff-key contract (`X-Townlight-Station-Staff-Key` matching `TOWNLIGHT_STATION_STAFF_API_KEY` plus `X-Townlight-Station-Role: staff`; unconfigured staff key returns `503`, wrong role or missing/invalid staff key returns `403`). A dedicated Agent Access UI panel or CLI command is pending; the API routes are the complete control surface today. On a Windows-installed recorder, the protected `settings.json` stores only the recorder `CONFIG_KEYS` and refuses `STAFF_API_KEY`; set `TOWNLIGHT_STATION_STAFF_API_KEY` as a Windows environment variable for the Station process so operator controls do not return `503`.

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
| `GET /health` | JSON liveness probe; returns `503` when the recorder database or background supervisor is not ready; returns `product`, `ready`, and `instance` (no version fields; use the `station_health` MCP tool for versions). (The packaged MSI 1.13.0.3 `/health` returns only a minimal readiness payload.) |
| `GET /robots.txt` | Crawler rules with `Content-Signal` matching active policy and `Allow` before `Disallow`; always available. Allows `/api/v1/public/`, `/health`, `/llms.txt`, and `/v1/public/playback/`, then disallows `/` (the operator console and every staff route) and `/api/v1/agent/` |
| `GET /llms.txt` | Plain-Markdown overview, public routes, operator controls, and human-only gates (`403 public_agents_disabled` when off) |
| `GET /api/v1/public/openapi.json` | Filtered OpenAPI 3.1 schema containing only public GET routes, with security schemes and requirements stripped (`403` when off) |

## Public Routes (enforced by public-agent policy and rate limit)

| Method & Path | Purpose |
| :--- | :--- |
| `GET /health` | Recorder readiness JSON (`product`, `ready`, `instance`; `503` when not ready; exempt from the public rate limit and OFF switch) |
| `GET /v1/public/playback/{identity}` | Public read-only MP4 video (`video/mp4`) for a published, staff-approved playout; `404` when missing or unpublished, `409` on integrity failure |
| `GET /v1/public/playback/{identity}/captions` | Public read-only WebVTT captions (`text/vtt`) for a published playout; `404` when missing or unpublished, `409` on integrity failure |
| `GET /v1/public/playback/{identity}/program` | Public read-only MPEG-TS program (`video/mp2t`) for a published playout; `404` when missing or unpublished, `409` on integrity failure |

The public OpenAPI schema at `/api/v1/public/openapi.json` contains only the GET public routes (`/health`, `/v1/public/playback/{identity}`, `/v1/public/playback/{identity}/captions`, `/v1/public/playback/{identity}/program`) and declares their response media types (`application/json`, `video/mp4`, `text/vtt`, and `video/mp2t`).

The operator console static assets (`/`, `/operator.js`, `/operator.css`) are served to browsers without a login and are excluded from the public OpenAPI schema, the public routes list in `/llms.txt`, `/robots.txt` allow rules, the public-agent OFF switch, and the public rate limit; agent Bearer tokens are blocked on them. Every staff route — `/v1/identity`, `/v1/recordings` (capture, list, detail, content, retry, stop, YouTube handoff), `/v1/live-sources`, `/v1/civiccast-feeds`, `/v1/youtube-uploads` (list and retry), `/v1/schedules` (create, list, cancel), `/v1/playouts` (create, list, detail, approve, publish), `/v1/on-air` (status, live override, return to schedule), `/v1/operator-ticket` — and every operator API route (`/operator/session`, `/operator/logout`, `/operator/renew`, `/operator/devices`, `/operator/input-test`, `/operator/input-test/content`, `/operator/storage`, `/operator/catalog`, `/operator/meeting/{identity}`, `/operator/meeting/{identity}/imported-recordings`, `/operator/handoff`) is excluded from the public OpenAPI schema, the public routes list in `/llms.txt`, `/robots.txt` allow rules, the public-agent OFF switch, and the public rate limit; they require the current Townlight staff session (`X-Townlight-Session`) or a same-origin operator session, and agent Bearer tokens are blocked on all of them.

Discovery (`/llms.txt`, `/api/v1/public/openapi.json`) uses one per-client sliding-window rate limit at the configured limit (`TOWNLIGHT_STATION_AGENT_RATE_LIMIT_PER_MINUTE`, default `60` per minute), and the three `/v1/public/playback/{identity}` routes use a separate per-client bucket at 10 times that limit, capped at `600` per minute (the maximum supported rate limit), so video range requests are not blocked by discovery traffic. Exceeding either bucket returns HTTP `429 Too Many Requests` with a `Retry-After` header, `{"error":{"code":"public_rate_limited",...}}`, and the safety headers (`Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, and the operator Content-Security-Policy). `/health` and `/robots.txt` are exempt from the public rate limit. The public rate limit is enforced per process in memory; with N server workers, a client can receive up to N times the configured limit.

Turning public agent access off (`public_agents_enabled=false`) returns HTTP `403` with `{"error":{"code":"public_agents_disabled",...}}` on `/llms.txt`, `/api/v1/public/openapi.json`, and the three `/v1/public/playback/{identity}` routes. Because those are shared public routes, this also blocks human visitors on them until public access is turned back on; `/health`, `/robots.txt`, the operator console, and the staff `/v1/*` routes remain available.

## Level 3 Delegated Agent Access (Operator-Controlled, Default Off)

1. An authenticated human operator enables delegated access with `PUT /api/v1/agent/policy` (`{"delegated_agents_enabled": true}`).
2. The operator mints a scoped token with `POST /api/v1/agent/tokens` (`{"name": "...", "scopes": ["read"]}`, optional `ttl_seconds`). The plaintext `tl_agent_<id>.<secret>` token is returned once; only its SHA-256 hash is persisted.
3. The agent calls `POST /api/v1/agent/mcp` with `Authorization: Bearer tl_agent_...` using JSON-RPC 2.0 (`initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`).

Available MCP tools (all require the `read` scope):

| Tool | Description |
| :--- | :--- |
| `station_health` | Return Townlight Station health status and version (`{"status":"ok","service":"townlight-station","version":"0.4.4","townlight_core_version":"1.3.0.dev7"}`). |

Every authenticated MCP call is recorded in the bounded persisted audit log (`GET /api/v1/agent/audit`) with `token_id`, `token_name`, `method`, `path_or_tool`, `outcome`, and `status_code`. `ping` calls update in-memory counters only and never evict tool-read audit entries. Revoking a token with `DELETE /api/v1/agent/tokens/{id}` immediately rejects further calls with `401 agent_token_revoked`.

## Human-Only Gates

The following routes are blocked for delegated `tl_agent_...` Bearer tokens with `403` (`This operation requires a human operator session.`), even when delegated access is enabled:

- Operator console static assets (`/`, `/operator.js`, `/operator.css`): served to browsers without a login; agent Bearer tokens blocked.
- Operator screen API routes (`/operator/session`, `/operator/logout`, `/operator/renew`, `/operator/devices`, `/operator/input-test`, `/operator/input-test/content`, `/operator/storage`, `/operator/catalog`, `/operator/meeting/{identity}`, `/operator/meeting/{identity}/imported-recordings`, `/operator/handoff`): agent tokens blocked; require the current Townlight staff session or a same-origin operator session.
- Station staff API routes (`/v1/identity`, `/v1/recordings`, `/v1/recordings/{identity}`, `/v1/recordings/{identity}/content`, `/v1/recordings/{identity}/retry`, `/v1/recordings/{identity}/stop`, `/v1/recordings/{identity}/youtube`, `/v1/live-sources`, `/v1/civiccast-feeds`, `/v1/youtube-uploads`, `/v1/youtube-uploads/{identity}/retry`, `/v1/schedules`, `/v1/schedules/{identity}/cancel`, `/v1/playouts`, `/v1/playouts/{identity}`, `/v1/playouts/{identity}/approve`, `/v1/playouts/{identity}/publish`, `/v1/on-air`, `/v1/on-air/live`, `/v1/on-air/return-to-schedule`, `/v1/operator-ticket`): agent tokens blocked; recording capture, scheduling, playout, publication, and policy changes require an authenticated human operator session.
- Agent Access policy, token, and audit administration (`/api/v1/agent/policy`, `/api/v1/agent/tokens`, `/api/v1/agent/audit`); requires the `X-Townlight-Station-Staff-Key` staff key (`TOWNLIGHT_STATION_STAFF_API_KEY`) with `X-Townlight-Station-Role: staff`
- API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`); agent tokens blocked. They remain reachable without a token on the loopback service (route schemas only, no data). The filtered public schema is `/api/v1/public/openapi.json`.

Discovery/health paths (`/health`, `/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`), the public playback routes (`/v1/public/playback/{identity}`, `/v1/public/playback/{identity}/captions`, `/v1/public/playback/{identity}/program`), and the MCP endpoint `/api/v1/agent/mcp` remain reachable with an agent Bearer token.

## Installing from Source

`townlight-core==1.3.0.dev7` is not published on PyPI. Install the pinned Core commit first, then install Station from `beta-1/`:

```bash
python -m pip install "townlight-core @ git+https://github.com/townlight/core.git@f55f4f5db382265e22aeda0d3dc0672a2af0e509"
python -m pip install -e ".[dev]"
```

## Verifying Locally

```bash
python <forkcommons-.github>/tools/forkcommons-agent-check/agent_check.py verify-manifest install-manifest.json
python <forkcommons-.github>/tools/forkcommons-agent-check/agent_check.py verify-live http://127.0.0.1:8756 --require-level 2 --public-openapi-path /api/v1/public/openapi.json
```

On Git Bash for Windows, prefix the `verify-live` command with `MSYS_NO_PATHCONV=1` so the `/api/v1/public/openapi.json` path is not rewritten.
