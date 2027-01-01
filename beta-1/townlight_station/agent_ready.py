# SPDX-License-Identifier: Apache-2.0
"""ForkCommons Agent-Ready Standard v1.0 wiring for Townlight Station."""

from __future__ import annotations

import os
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.routing import APIRoute, request_response
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse, PlainTextResponse, Response
from townlight_core.agent_ready import (
    MAX_RATE_LIMIT_PER_MINUTE,
    AgentAccessStore,
    HumanOnlyAccessError,
    SlidingWindowRateLimiter,
    assert_human_only_route,
    load_policy_from_env,
    mount_agent_ready,
)
from townlight_core.agent_ready.openapi import (
    DEFAULT_OPENAPI_EXACT,
    DEFAULT_PRIVATE_PREFIXES,
    DEFAULT_PUBLIC_PREFIXES,
    matches_public_path,
    strip_root_prefix,
)
from townlight_core.auth import staff_key_gate

ENV_PREFIX = "TOWNLIGHT_STATION"
AGENT_ROUTES_PREFIX = "/api/v1/agent"
_PUBLIC_PREFIXES = ("/v1/public/playback/",)
PUBLIC_ROUTES = (
    "/health",
    "/v1/public/playback/{identity}",
    "/v1/public/playback/{identity}/captions",
    "/v1/public/playback/{identity}/program",
)
_DISCOVERY_EXACT_PATHS = frozenset(
    {
        "/health",
        "/robots.txt",
        "/llms.txt",
        "/api/v1/public/openapi.json",
    }
)
_SELF_HANDLED_PATHS = frozenset({"/robots.txt", "/health", "/healthz"})
_RATE_LIMITED_DISCOVERY_PATHS = frozenset({"/llms.txt", "/api/v1/public/openapi.json"})
_ALLOWED_EXACT = tuple(dict.fromkeys([*DEFAULT_OPENAPI_EXACT, *PUBLIC_ROUTES]))
_ALLOWED_PREFIXES = tuple(dict.fromkeys([*DEFAULT_PUBLIC_PREFIXES, *_PUBLIC_PREFIXES]))
_STAFF_PREFIXES = (
    "/v1/identity",
    "/v1/recordings",
    "/v1/live-sources",
    "/v1/civiccast-feeds",
    "/v1/youtube-uploads",
    "/v1/schedules",
    "/v1/playouts",
    "/v1/on-air",
    "/v1/operator-ticket",
    "/operator/",
)
_OPERATOR_STATIC_PATHS = ("/operator.js", "/operator.css")
_PLAYBACK_RATE_LIMIT_MULTIPLIER = 10
_SAFETY_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
}
_DENIED_PREFIXES = tuple(
    dict.fromkeys(
        [
            *DEFAULT_PRIVATE_PREFIXES,
            *_STAFF_PREFIXES,
            "/operator",
            *_OPERATOR_STATIC_PATHS,
        ]
    )
)
_LLMS_STATUS_SECTION = (
    "\n## Operator Control Surface Status\n"
    "- Agent Access policy, token, and audit controls are API-only on unreleased `main`; "
    "a dedicated Agent Access UI panel or CLI is pending. They require the "
    "`X-Townlight-Station-Staff-Key` staff key (`TOWNLIGHT_STATION_STAFF_API_KEY`) with "
    "`X-Townlight-Station-Role: staff`.\n"
    "- Turning public agent access off also returns 403 `public_agents_disabled` on the shared "
    "public playback routes (`/v1/public/playback/{identity}`, "
    "`/v1/public/playback/{identity}/captions`, and "
    "`/v1/public/playback/{identity}/program`) for human visitors until it is turned back on; "
    "`/health` and `/robots.txt` remain available, and the staff `/v1/*` recording, scheduling, "
    "playout, and operator routes keep working.\n"
    "- Public rate limiting uses one per-client bucket for discovery (`/llms.txt`, "
    "`/api/v1/public/openapi.json`) at the configured limit and a separate per-client bucket "
    "for the public playback routes at 10 times that limit, capped at 600 per minute (the maximum "
    "supported rate limit), so video range requests are not blocked by discovery traffic.\n"
)

_require_staff_key = staff_key_gate(
    "TOWNLIGHT_STATION_STAFF_API_KEY", "X-Townlight-Station-Staff-Key"
)


def resolve_agent_access_path() -> Path:
    """Resolve the persistent AgentAccessStore sidecar path for Townlight Station."""
    override = os.environ.get("TOWNLIGHT_STATION_AGENT_ACCESS_PATH", "").strip()
    if override:
        return Path(override).expanduser()
    profile_root = os.environ.get("TOWNLIGHT_PROFILE_ROOT", "").strip()
    if profile_root:
        return Path(profile_root).expanduser() / "agent-access" / "townlight-station.json"
    if os.environ.get("TOWNLIGHT_STATION_TESTING", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }:
        return Path(tempfile.gettempdir()) / "townlight-agent-access" / (
            f"townlight-station-{os.getpid()}-{uuid.uuid4().hex[:8]}.json"
        )
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return (
            Path(local_app_data)
            / "CivicSuite"
            / "agent-access"
            / "townlight-station.json"
        )
    return (
        Path.home()
        / ".local"
        / "state"
        / "townlight"
        / "agent-access"
        / "townlight-station.json"
    )


def _resolve_app_path(raw_path: str, root_path: str) -> str:
    """Strip the ASGI root_path, falling back to a literal strip for odd root_path values.

    Core's ``strip_root_prefix`` normalizes duplicate slashes in ``root_path``, so a
    root_path such as ``/a//b`` is not stripped and would bypass the public policy
    and rate-limit checks. A literal prefix strip keeps the OFF switch fail-closed.
    """
    app_path = strip_root_prefix(raw_path, root_path)
    if root_path:
        raw = "/" + raw_path.rstrip("\r\n").lstrip("/")
        rp = "/" + root_path.strip("/")
        if raw == rp:
            return "/"
        if raw.startswith(rp + "/"):
            return "/" + raw[len(rp) :].lstrip("/")
    return app_path


def is_public_agent_read_path(path: str) -> bool:
    """Return True for discovery, public playback, and core agent routes."""
    if path in _DISCOVERY_EXACT_PATHS:
        return True
    if path == AGENT_ROUTES_PREFIX or path.startswith(AGENT_ROUTES_PREFIX + "/"):
        return True
    if path.startswith(_PUBLIC_PREFIXES):
        return True
    return path in PUBLIC_ROUTES


def require_agent_operator(request: Request) -> str:
    """Operator dependency: authenticated human staff-key session."""
    principal = _require_staff_key(
        role=request.headers.get("X-Townlight-Station-Role"),
        staff_key=request.headers.get("X-Townlight-Station-Staff-Key"),
    )
    return principal.token_fingerprint or "townlight-station-staff"


def _station_health() -> dict[str, Any]:
    from townlight_core import __version__ as core_version

    from townlight_station import VERSION

    return {
        "status": "ok",
        "service": "townlight-station",
        "version": VERSION,
        "townlight_core_version": core_version,
    }


class _PublicRateLimiter:
    """Shared public sliding-window limiter with a test-only reset hook."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._limiter = SlidingWindowRateLimiter()

    def check(self, key: str, *, limit_per_minute: int) -> tuple[bool, int]:
        with self._lock:
            return self._limiter.check(key, limit_per_minute=limit_per_minute)

    def reset(self) -> None:
        with self._lock:
            self._limiter = SlidingWindowRateLimiter()


def _make_llms_wrapper(original: Any) -> Any:
    def _llms_with_status(request: Request) -> Response:
        response = original(request)
        if not isinstance(response, PlainTextResponse) or response.status_code != 200:
            return response
        text = response.body.decode("utf-8")
        text = text.replace(
            "host module supplies operator UI controls",
            "operator controls are API-only on unreleased `main`, dedicated UI/CLI pending",
        )
        text = text.replace(
            "- Operator controls (human operator session only): ",
            "- Operator controls (human operator session only; API-only on unreleased `main`, "
            "dedicated UI/CLI pending; requires the `X-Townlight-Station-Staff-Key` staff key "
            "(`TOWNLIGHT_STATION_STAFF_API_KEY`) with `X-Townlight-Station-Role: staff`): ",
        )
        text = text.replace(
            "Municipal publication windows, policy changes, and token administration",
            "Recording capture, scheduling, playout, publication, and policy changes",
        )
        text = text.replace(
            "- Recording capture, scheduling, playout, publication, and policy changes require an authenticated human operator session and are blocked for agent Bearer tokens.",
            "- Recording capture, scheduling, playout, publication, and policy changes require an authenticated human operator session and are blocked for agent Bearer tokens.\n"
            "- Station staff routes (`/v1/identity`, `/v1/recordings`, `/v1/recordings/{identity}`, `/v1/recordings/{identity}/content`, `/v1/recordings/{identity}/retry`, `/v1/recordings/{identity}/stop`, `/v1/recordings/{identity}/youtube`, `/v1/live-sources`, `/v1/civiccast-feeds`, `/v1/youtube-uploads`, `/v1/youtube-uploads/{identity}/retry`, `/v1/schedules`, `/v1/schedules/{identity}/cancel`, `/v1/playouts`, `/v1/playouts/{identity}`, `/v1/playouts/{identity}/approve`, `/v1/playouts/{identity}/publish`, `/v1/on-air`, `/v1/on-air/live`, `/v1/on-air/return-to-schedule`, `/v1/operator-ticket`) require the current Townlight staff session (`X-Townlight-Session`) or a same-origin operator session; agent Bearer tokens are blocked.\n"
            "- Operator screen static assets (`/`, `/operator.js`, `/operator.css`) are served to browsers without a login and are blocked for agent Bearer tokens.\n"
            "- Operator screen API routes (`/operator/session`, `/operator/logout`, `/operator/renew`, `/operator/devices`, `/operator/input-test`, `/operator/input-test/content`, `/operator/storage`, `/operator/catalog`, `/operator/meeting/{identity}`, `/operator/meeting/{identity}/imported-recordings`, `/operator/handoff`) require the current Townlight staff session or a same-origin operator session and are blocked for agent Bearer tokens.\n"
            "- API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`) are blocked for agent Bearer tokens; they remain reachable without a token on the loopback service (route schemas only, no data), and the filtered public schema is `/api/v1/public/openapi.json`.",
        )
        if "## Operator Control Surface Status" not in text:
            status_block = _LLMS_STATUS_SECTION.lstrip("\n")
            if "## References" in text:
                text = text.replace("## References", status_block + "\n## References", 1)
            else:
                text = text.rstrip("\n") + "\n" + _LLMS_STATUS_SECTION
        if "- Agent API guide:" not in text:
            text = text.rstrip("\n") + (
                "\n- Agent API guide: https://github.com/townlight/station/blob/main/docs/AGENT-API.md\n"
            )
        return PlainTextResponse(
            text,
            status_code=response.status_code,
            media_type=response.media_type,
        )

    _llms_with_status._townlight_station_llms_wrapped = True  # type: ignore[attr-defined]
    return _llms_with_status


def _wrap_llms_route(app: FastAPI) -> None:
    """Adjust core /llms.txt wording for Townlight Station's API-only operator surface."""
    for route in app.router.routes:
        if not isinstance(route, APIRoute) or route.path != "/llms.txt":
            continue
        if "GET" not in route.methods:
            continue
        if getattr(route.endpoint, "_townlight_station_llms_wrapped", False):
            return
        wrapper = _make_llms_wrapper(route.endpoint)
        route.endpoint = wrapper
        route.dependant.call = wrapper
        route.app = request_response(route.get_route_handler())
        return


def mount_station_agent_ready(app: FastAPI) -> AgentAccessStore:
    """Mount Level 0-3 Agent-Ready discovery, policy, MCP, and audit routes."""
    from townlight_station import VERSION

    store = AgentAccessStore(
        resolve_agent_access_path(),
        valid_scopes=("read",),
        default_policy=load_policy_from_env(ENV_PREFIX),
    )
    app.state.agent_access_store = store
    public_limiter = _PublicRateLimiter()
    app.state.public_rate_limiter = public_limiter
    playback_limiter = _PublicRateLimiter()
    app.state.playback_rate_limiter = playback_limiter

    @app.middleware("http")
    async def _human_only_gate(request: Request, call_next: Any) -> Any:
        raw_path = request.scope.get("path") or request.url.path
        root_path = request.scope.get("root_path") or ""
        app_path = _resolve_app_path(raw_path, root_path)
        if not is_public_agent_read_path(app_path):
            try:
                assert_human_only_route(request)
            except HumanOnlyAccessError as exc:
                return JSONResponse(
                    status_code=exc.status_code,
                    content={"detail": exc.detail},
                    headers=_SAFETY_HEADERS,
                )
        return await call_next(request)

    @app.middleware("http")
    async def _public_policy_and_rate_limit(request: Request, call_next: Any) -> Any:
        raw_path = request.scope.get("path") or request.url.path
        root_path = request.scope.get("root_path") or ""
        app_path = _resolve_app_path(raw_path, root_path)
        if not is_public_agent_read_path(app_path) or app_path in _SELF_HANDLED_PATHS:
            return await call_next(request)
        enforce_policy = app_path in _RATE_LIMITED_DISCOVERY_PATHS or matches_public_path(
            raw_path,
            allowed_exact=_ALLOWED_EXACT,
            allowed_prefixes=_ALLOWED_PREFIXES,
            denied_prefixes=_DENIED_PREFIXES,
            root_path=root_path,
        )
        if not enforce_policy:
            return await call_next(request)
        policy = await run_in_threadpool(store.policy)
        if not policy.public_agents_enabled:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "public_agents_disabled",
                        "message": "Public agent access is disabled by the operator.",
                    }
                },
                headers=_SAFETY_HEADERS,
            )
        client_key = request.client.host if request.client and request.client.host else "unknown"
        is_playback = app_path.startswith(_PUBLIC_PREFIXES)
        limiter = playback_limiter if is_playback else public_limiter
        limit_per_minute = policy.rate_limit_per_minute
        if is_playback:
            limit_per_minute = min(
                MAX_RATE_LIMIT_PER_MINUTE,
                limit_per_minute * _PLAYBACK_RATE_LIMIT_MULTIPLIER,
            )
        allowed, retry_after = limiter.check(
            client_key,
            limit_per_minute=limit_per_minute,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "public_rate_limited",
                        "message": "Too many public agent requests. Please slow down.",
                    }
                },
                headers={**_SAFETY_HEADERS, "Retry-After": str(retry_after)},
            )
        return await call_next(request)

    @app.middleware("http")
    async def _safety_headers(request: Request, call_next: Any) -> Any:
        response = await call_next(request)
        for key, value in _SAFETY_HEADERS.items():
            response.headers.setdefault(key, value)
        return response

    mount_agent_ready(
        app,
        product_name="Townlight Station",
        version=VERSION,
        summary=(
            "Local meeting-recording and proceedings-handoff service bundled in "
            "Townlight for Windows."
        ),
        store=store,
        require_operator=require_agent_operator,
        public_routes=PUBLIC_ROUTES,
        allow_robot_paths=(
            "/api/v1/public/",
            "/health",
            "/llms.txt",
            "/v1/public/playback/",
        ),
        disallow_robot_paths=(
            "/",
            "/api/v1/agent/",
        ),
        mcp_tools={
            "station_health": (
                "read",
                "Return Townlight Station health status and version.",
                _station_health,
            ),
        },
        enforce_public_policy=False,
        public_rate_limit=False,
        openapi_denied_prefixes=(
            *_STAFF_PREFIXES,
            "/operator",
            *_OPERATOR_STATIC_PATHS,
        ),
        docs_url="https://github.com/townlight/station/blob/main/USER-MANUAL.md",
        repository_url="https://github.com/townlight/station",
    )
    _wrap_llms_route(app)
    return store
