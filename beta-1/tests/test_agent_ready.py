# SPDX-License-Identifier: Apache-2.0
"""Agent-Ready Standard v1.0 regression tests for Townlight Station."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib import robotparser

import pytest
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient
from townlight_core import __version__ as CORE_VERSION
from townlight_core.agent_ready import load_policy_from_env

from townlight_station import VERSION
from townlight_station.agent_ready import (
    _DENIED_PREFIXES,
    ENV_PREFIX,
    PUBLIC_ROUTES,
    is_public_agent_read_path,
    mount_station_agent_ready,
    require_agent_operator,
    resolve_agent_access_path,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = Path(__file__).resolve().parents[1] / "townlight_station"
STAFF_HEADERS = {
    "X-Townlight-Station-Staff-Key": "test-only-key",
    "X-Townlight-Station-Role": "staff",
}
PUBLIC_GET_ROUTES = tuple(PUBLIC_ROUTES)
_ROUTE_RE = re.compile(r"@app\.(?:get|post|put|delete|patch)\(\s*'([^']+)'")


def _build_app() -> FastAPI:
    app = FastAPI(title="Townlight Station Test Harness")

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"product": "townlight-station", "ready": True, "instance": "test"}

    @app.get("/")
    def page() -> PlainTextResponse:
        return PlainTextResponse("operator")

    @app.get("/operator.js")
    def script() -> PlainTextResponse:
        return PlainTextResponse("js", media_type="text/javascript")

    @app.get("/operator.css")
    def style() -> PlainTextResponse:
        return PlainTextResponse("css", media_type="text/css")

    @app.get("/v1/public/playback/{identity}")
    def public_playback(identity: str) -> dict[str, Any]:
        return {"playback": identity}

    @app.get("/v1/public/playback/{identity}/captions")
    def public_captions(identity: str) -> PlainTextResponse:
        return PlainTextResponse("WEBVTT", media_type="text/vtt")

    @app.get("/v1/public/playback/{identity}/program")
    def public_program(identity: str) -> dict[str, Any]:
        return {"program": identity}

    @app.get("/v1/identity")
    def identity() -> dict[str, Any]:
        return {"product": "townlight-station"}

    @app.post("/v1/recordings", status_code=202)
    def capture() -> dict[str, Any]:
        return {"status": "queued"}

    @app.get("/v1/recordings")
    def list_records() -> list[Any]:
        return []

    @app.get("/v1/recordings/{identity}")
    def get_record(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.get("/v1/recordings/{identity}/content")
    def content(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/recordings/{identity}/retry", status_code=202)
    def retry(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/recordings/{identity}/stop", status_code=202)
    def stop(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/recordings/{identity}/youtube", status_code=202)
    def youtube(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.get("/v1/live-sources")
    def live_sources() -> list[Any]:
        return []

    @app.get("/v1/civiccast-feeds")
    def feeds() -> list[Any]:
        return []

    @app.get("/v1/youtube-uploads")
    def uploads() -> list[Any]:
        return []

    @app.post("/v1/youtube-uploads/{identity}/retry", status_code=202)
    def retry_upload(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/schedules", status_code=202)
    def schedule() -> dict[str, Any]:
        return {"status": "queued"}

    @app.get("/v1/schedules")
    def schedules() -> list[Any]:
        return []

    @app.post("/v1/schedules/{identity}/cancel", status_code=202)
    def cancel(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/playouts", status_code=202)
    def playout() -> dict[str, Any]:
        return {"status": "queued"}

    @app.get("/v1/playouts")
    def playouts() -> list[Any]:
        return []

    @app.get("/v1/playouts/{identity}")
    def playout_one(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/playouts/{identity}/approve", status_code=202)
    def approve(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.post("/v1/playouts/{identity}/publish", status_code=202)
    def publish(identity: str) -> dict[str, Any]:
        return {"id": identity}

    @app.get("/v1/on-air")
    def on_air() -> dict[str, Any]:
        return {}

    @app.post("/v1/on-air/live", status_code=202)
    def on_air_live() -> dict[str, Any]:
        return {}

    @app.post("/v1/on-air/return-to-schedule", status_code=202)
    def return_schedule() -> dict[str, Any]:
        return {}

    @app.post("/v1/operator-ticket")
    def ticket() -> dict[str, Any]:
        return {"ticket": "x"}

    @app.post("/operator/session")
    def session() -> dict[str, Any]:
        return {"connected": True}

    @app.post("/operator/logout")
    def logout() -> dict[str, Any]:
        return {"connected": False}

    @app.post("/operator/renew")
    def renew() -> dict[str, Any]:
        return {"connected": True}

    @app.get("/operator/devices")
    def devices() -> list[Any]:
        return []

    @app.post("/operator/devices")
    def save_devices() -> dict[str, Any]:
        return {}

    @app.post("/operator/input-test")
    def input_test() -> dict[str, Any]:
        return {}

    @app.get("/operator/input-test/content")
    def input_test_content() -> dict[str, Any]:
        return {}

    @app.get("/operator/storage")
    def storage() -> dict[str, Any]:
        return {}

    @app.get("/operator/catalog")
    def catalog() -> dict[str, Any]:
        return {}

    @app.get("/operator/meeting/{identity}")
    def meeting(identity: str) -> dict[str, Any]:
        return {}

    @app.get("/operator/meeting/{identity}/imported-recordings")
    def imported(identity: str) -> list[Any]:
        return []

    @app.post("/operator/meeting/{identity}/imported-recordings")
    def stage(identity: str) -> dict[str, Any]:
        return {}

    @app.post("/operator/handoff")
    def handoff() -> dict[str, Any]:
        return {}

    mount_station_agent_ready(app)
    return app


APP: Any = None


@pytest.fixture(autouse=True)
def _app(_isolated_agent_ready_env: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    global APP
    monkeypatch.setenv("TOWNLIGHT_STATION_STAFF_API_KEY", "test-only-key")
    APP = _build_app()
    try:
        yield APP
    finally:
        APP = None


@pytest.fixture(autouse=True)
def _reset_agent_policy(_app: FastAPI) -> Any:
    store = _app.state.agent_access_store
    store.update_policy(
        public_agents_enabled=True,
        ai_training_allowed=False,
        delegated_agents_enabled=False,
        rate_limit_per_minute=60,
    )
    _app.state.public_rate_limiter.reset()
    _app.state.playback_rate_limiter.reset()
    yield
    store.update_policy(
        public_agents_enabled=True,
        ai_training_allowed=False,
        delegated_agents_enabled=False,
        rate_limit_per_minute=60,
    )


def _client(ip: str = "198.51.100.20") -> TestClient:
    assert APP is not None
    return TestClient(APP, client=(ip, 50000))


def _operator_client() -> TestClient:
    assert APP is not None
    return TestClient(APP, client=("127.0.0.1", 50000))


class _UvicornRootPath:
    """Simulate uvicorn setting scope['path'] = root_path + request path."""

    def __init__(self, app: Any, root_path: str) -> None:
        self.app = app
        self.root_path = root_path

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http":
            scope = dict(scope)
            scope["root_path"] = self.root_path
            scope["path"] = self.root_path + scope["path"]
        await self.app(scope, receive, send)


def _source_routes() -> set[str]:
    paths: set[str] = set()
    for name in ("api.py", "delivery.py", "operations.py", "operator.py"):
        text = (PACKAGE_ROOT / name).read_text(encoding="utf-8")
        paths.update(_ROUTE_RE.findall(text))
    return paths


def test_discovery_endpoints_and_public_openapi() -> None:
    client = _client("198.51.100.21")
    health = client.get("/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["product"] == "townlight-station"
    assert payload["ready"] is True

    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    robots_text = robots.text
    assert "# ForkCommons Agent-Ready Standard v1.0" in robots_text
    assert "Content-Signal: search=yes, ai-input=yes, ai-train=no" in robots_text
    assert robots_text.index("Allow:") < robots_text.index("Disallow:")
    for route in ("/api/v1/public/", "/health", "/llms.txt", "/v1/public/playback/"):
        assert f"Allow: {route}" in robots_text, route

    parser = robotparser.RobotFileParser()
    parser.parse(robots_text.splitlines())
    assert parser.can_fetch("*", "/health")
    assert parser.can_fetch("*", "/llms.txt")
    assert parser.can_fetch("*", "/api/v1/public/openapi.json")
    assert parser.can_fetch("*", "/v1/public/playback/example")
    assert parser.can_fetch("*", "/v1/public/playback/example/captions")
    assert parser.can_fetch("*", "/v1/public/playback/example/program")
    assert not parser.can_fetch("*", "/")
    assert not parser.can_fetch("*", "/v1/recordings")
    assert not parser.can_fetch("*", "/v1/playouts/example/publish")
    assert not parser.can_fetch("*", "/operator/session")
    assert not parser.can_fetch("*", "/operator.js")
    assert not parser.can_fetch("*", "/api/v1/agent/mcp")
    assert not parser.can_fetch("*", "/openapi.json")
    assert not parser.can_fetch("*", "/docs")
    assert not parser.can_fetch("*", "/redoc")

    llms = client.get("/llms.txt")
    assert llms.status_code == 200
    assert "Townlight Station" in llms.text
    assert VERSION in llms.text
    for route in PUBLIC_ROUTES:
        assert route in llms.text
    assert "operator controls are API-only on unreleased `main`, dedicated UI/CLI pending" in llms.text
    assert "Recording capture, scheduling, playout, publication, and policy changes" in llms.text
    assert "Municipal publication windows" not in llms.text
    assert "host module supplies operator UI controls" not in llms.text
    assert "## Operator Control Surface Status" in llms.text
    assert "Turning public agent access off also returns 403" in llms.text
    assert "Station staff routes" in llms.text
    assert (
        "Operator screen static assets (`/`, `/operator.js`, `/operator.css`) are served to "
        "browsers without a login and are blocked for agent Bearer tokens." in llms.text
    )
    assert "Operator screen API routes" in llms.text
    assert "separate per-client bucket" in llms.text
    assert (
        "API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`) "
        "are blocked for agent Bearer tokens; they remain reachable without a token on the "
        "loopback service" in llms.text
    )
    assert "TOWNLIGHT_STATION_STAFF_API_KEY" in llms.text
    assert "X-Townlight-Station-Staff-Key" in llms.text
    assert "- Agent API guide: https://github.com/townlight/station/blob/main/docs/AGENT-API.md" in llms.text

    public_openapi = client.get("/api/v1/public/openapi.json")
    assert public_openapi.status_code == 200
    schema = public_openapi.json()
    assert set(schema["paths"]) == set(PUBLIC_GET_ROUTES)
    assert "securitySchemes" not in schema.get("components", {})
    for item in schema["paths"].values():
        for operation in item.values():
            assert "security" not in operation
    for denied in (
        "/v1/recordings",
        "/v1/playouts",
        "/v1/schedules",
        "/v1/on-air",
        "/v1/operator-ticket",
        "/operator/",
        "/operator.js",
        "/operator.css",
    ):
        assert denied in _DENIED_PREFIXES, denied
    for private_path in (
        "/",
        "/operator.js",
        "/operator.css",
        "/operator/session",
        "/operator/devices",
        "/v1/identity",
        "/v1/recordings",
        "/v1/recordings/{identity}",
        "/v1/recordings/{identity}/content",
        "/v1/recordings/{identity}/retry",
        "/v1/recordings/{identity}/stop",
        "/v1/recordings/{identity}/youtube",
        "/v1/live-sources",
        "/v1/civiccast-feeds",
        "/v1/youtube-uploads",
        "/v1/youtube-uploads/{identity}/retry",
        "/v1/schedules",
        "/v1/schedules/{identity}/cancel",
        "/v1/playouts",
        "/v1/playouts/{identity}",
        "/v1/playouts/{identity}/approve",
        "/v1/playouts/{identity}/publish",
        "/v1/on-air",
        "/v1/on-air/live",
        "/v1/on-air/return-to-schedule",
        "/v1/operator-ticket",
        "/api/v1/agent/policy",
        "/api/v1/agent/tokens",
        "/api/v1/agent/audit",
        "/api/v1/agent/mcp",
    ):
        assert private_path not in schema["paths"], private_path

    full_paths = APP.openapi()["paths"]
    for route in PUBLIC_ROUTES:
        assert route in full_paths, f"runtime app missing public route {route}"

    static_llms = (REPO_ROOT / "docs" / "llms.txt").read_text(encoding="utf-8")
    assert llms.text.splitlines() == static_llms.splitlines()
    static_api = (REPO_ROOT / "docs" / "AGENT-API.md").read_text(encoding="utf-8")
    for route in PUBLIC_ROUTES:
        assert route in static_llms
        assert route in static_api
    assert "Municipal publication windows" not in static_llms
    assert "Recording capture, scheduling, playout, publication, and policy changes" in static_llms
    assert "## Operator Control Surface Status" in static_llms
    assert "townlight_core_version" in static_api
    assert "1.3.0.dev6" in static_api
    assert "TOWNLIGHT_STATION_STAFF_API_KEY" in static_api
    assert "townlight-station.json" in static_api
    assert "/v1/public/playback/{identity}" in static_api

    manifest = json.loads((REPO_ROOT / "install-manifest.json").read_text(encoding="utf-8"))
    assert manifest["product"] == "Townlight Station"
    assert manifest["version"] == "0.4.4"
    assert manifest["agent_readiness_level"] == 1
    assert manifest["unreleased_main_level"] == 3
    assert manifest["public_endpoints"]["api_base"] == "/v1/public"
    platform = manifest["platforms"][0]
    assert platform["install_kind"] == "msi"
    assert "Townlight for Windows 1.13.0.3 MSI" in platform["signature_note"]
    assert "no standalone Station installer or release" in platform["signature_note"]
    assert "1.3.0.dev4" in platform["signature_note"]
    assert any("X-Townlight-Station-Staff-Key" in gate for gate in manifest["human_only_gates"])
    assert any("/v1/recordings" in gate for gate in manifest["human_only_gates"])
    assert any("Operator screen static assets" in gate for gate in manifest["human_only_gates"])
    assert any("Operator screen API routes" in gate for gate in manifest["human_only_gates"])
    assert any("remain reachable without a token" in gate for gate in manifest["human_only_gates"])
    assert any("/openapi.json" in gate for gate in manifest["human_only_gates"])


def test_public_agents_off_switch_and_staff_routes_still_work() -> None:
    public_client = _client("198.51.100.22")
    operator_client = _operator_client()
    assert public_client.get("/v1/public/playback/abc").status_code == 200
    assert public_client.get("/v1/public/playback/abc/captions").status_code == 200
    assert public_client.get("/v1/public/playback/abc/program").status_code == 200
    assert public_client.get("/health").status_code == 200
    assert public_client.get("/robots.txt").status_code == 200

    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"public_agents_enabled": False},
    )
    assert policy.status_code == 200, policy.text
    assert policy.json()["public_agents_enabled"] is False

    robots = public_client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Content-Signal: search=no, ai-input=no, ai-train=no" in robots.text
    assert "Disallow: /" in robots.text

    for path in (
        "/llms.txt",
        "/api/v1/public/openapi.json",
        "/v1/public/playback/abc",
        "/v1/public/playback/abc/captions",
        "/v1/public/playback/abc/program",
    ):
        response = public_client.get(path)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "public_agents_disabled"
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["content-security-policy"] == (
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )

    assert public_client.get("/health").status_code == 200
    assert public_client.get("/robots.txt").status_code == 200

    # Staff routes and the operator screen remain reachable when public agents are off.
    for path in ("/", "/operator.js", "/operator.css", "/v1/recordings", "/v1/identity", "/openapi.json"):
        response = public_client.get(path)
        assert response.status_code == 200, path


def test_public_rate_limit_and_health_exemption() -> None:
    operator_client = _operator_client()
    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"rate_limit_per_minute": 1},
    )
    assert policy.status_code == 200

    client = _client("198.51.100.23")
    for _ in range(10):
        ok = client.get("/v1/public/playback/abc")
        assert ok.status_code == 200
    limited = client.get("/v1/public/playback/abc")
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) >= 1
    assert limited.json()["error"]["code"] == "public_rate_limited"
    assert limited.headers["cache-control"] == "no-store"
    assert limited.headers["x-content-type-options"] == "nosniff"
    assert limited.headers["referrer-policy"] == "no-referrer"
    assert limited.headers["content-security-policy"] == (
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    assert client.get("/health").status_code == 200
    assert client.get("/robots.txt").status_code == 200

    # Public playback routes share the separate playback bucket (10x the configured limit).
    for path in (
        "/v1/public/playback/abc/captions",
        "/v1/public/playback/abc/program",
    ):
        limited = client.get(path)
        assert limited.status_code == 429, path
        assert int(limited.headers["retry-after"]) >= 1
        assert limited.json()["error"]["code"] == "public_rate_limited"

    # Discovery uses its own per-client bucket at the configured limit.
    first_discovery = client.get("/llms.txt")
    assert first_discovery.status_code == 200
    discovery_limited = client.get("/api/v1/public/openapi.json")
    assert discovery_limited.status_code == 429
    assert discovery_limited.json()["error"]["code"] == "public_rate_limited"

    # Staff routes are not subject to the public buckets.
    assert client.get("/v1/recordings").status_code == 200

    # A different client address gets its own buckets.
    other = _client("198.51.100.29")
    for _ in range(10):
        assert other.get("/v1/public/playback/abc").status_code == 200
    other_limited = other.get("/v1/public/playback/abc")
    assert other_limited.status_code == 429
    assert other_limited.json()["error"]["code"] == "public_rate_limited"


def test_playback_rate_limit_is_capped_at_600_when_configured_limit_is_above_60() -> None:
    operator_client = _operator_client()
    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"rate_limit_per_minute": 61},
    )
    assert policy.status_code == 200

    client = _client("198.51.100.25")
    for _ in range(600):
        ok = client.get("/v1/public/playback/abc")
        assert ok.status_code == 200
    limited = client.get("/v1/public/playback/abc")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "public_rate_limited"

    # Discovery keeps its own bucket at the configured limit (61), not the playback cap.
    for _ in range(61):
        ok = client.get("/llms.txt")
        assert ok.status_code == 200
    discovery_limited = client.get("/llms.txt")
    assert discovery_limited.status_code == 429
    assert discovery_limited.json()["error"]["code"] == "public_rate_limited"


def test_delegated_mcp_lifecycle_audit_and_revocation() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=STAFF_HEADERS,
        json={"name": "station-test-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201, minted.text
    token = minted.json()["bearer_token"]
    token_id = minted.json()["token"]["id"]
    agent_headers = {"Authorization": f"Bearer {token}"}
    agent_client = _client("198.51.100.24")

    disabled = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert disabled.status_code == 403
    assert disabled.json()["error"]["code"] == "delegated_agents_disabled"

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"delegated_agents_enabled": True},
    )
    assert enabled.status_code == 200

    init = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )
    assert init.status_code == 200
    assert init.json()["result"]["serverInfo"]["name"] == "Townlight Station"

    notified = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "method": "notifications/initialized"},
    )
    assert notified.status_code == 202

    tools = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    )
    tool_names = {tool["name"] for tool in tools.json()["result"]["tools"]}
    assert tool_names == {"station_health"}

    call_health = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "station_health", "arguments": {}},
        },
    )
    assert call_health.status_code == 200
    health_payload = json.loads(call_health.json()["result"]["content"][0]["text"])
    assert health_payload["status"] == "ok"
    assert health_payload["service"] == "townlight-station"
    assert health_payload["version"] == VERSION
    assert health_payload["townlight_core_version"] == CORE_VERSION

    for _ in range(5):
        ping = agent_client.post(
            "/api/v1/agent/mcp",
            headers=agent_headers,
            json={"jsonrpc": "2.0", "id": 5, "method": "ping"},
        )
        assert ping.status_code == 200

    audit = operator_client.get("/api/v1/agent/audit", headers=STAFF_HEADERS)
    assert audit.status_code == 200
    audit_payload = audit.json()
    assert audit_payload["ping_count"] >= 5
    entries = audit_payload["entries"]
    assert any(entry["path_or_tool"] == "mcp:tool:station_health" for entry in entries)
    for entry in entries:
        assert {"token_id", "token_name", "method", "path_or_tool", "outcome", "status_code"} <= set(
            entry
        )

    tokens = operator_client.get("/api/v1/agent/tokens", headers=STAFF_HEADERS)
    assert tokens.status_code == 200
    assert token not in tokens.text

    revoked = operator_client.delete(
        f"/api/v1/agent/tokens/{token_id}",
        headers=STAFF_HEADERS,
    )
    assert revoked.status_code == 200
    after_revoke = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 6, "method": "tools/list"},
    )
    assert after_revoke.status_code == 401
    assert after_revoke.json()["error"]["code"] == "agent_token_revoked"


def test_human_only_gate_blocks_agent_tokens_on_staff_routes_and_controls() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=STAFF_HEADERS,
        json={"name": "human-gate-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201
    agent_headers = {"Authorization": f"Bearer {minted.json()['bearer_token']}"}
    agent_client = _client("198.51.100.25")

    for method, path, payload in (
        ("GET", "/", None),
        ("GET", "/operator.js", None),
        ("GET", "/operator.css", None),
        ("POST", "/operator/session", {"ticket": "x"}),
        ("POST", "/operator/logout", None),
        ("POST", "/operator/renew", None),
        ("GET", "/operator/devices", None),
        ("POST", "/operator/devices", {}),
        ("POST", "/operator/input-test", {}),
        ("GET", "/operator/input-test/content", None),
        ("GET", "/operator/storage", None),
        ("GET", "/operator/catalog", None),
        ("GET", "/operator/meeting/abc", None),
        ("GET", "/operator/meeting/abc/imported-recordings", None),
        ("POST", "/operator/meeting/abc/imported-recordings", {}),
        ("POST", "/operator/handoff", {}),
        ("POST", "/v1/operator-ticket", None),
        ("GET", "/v1/identity", None),
        ("POST", "/v1/recordings", {}),
        ("GET", "/v1/recordings", None),
        ("GET", "/v1/recordings/abc", None),
        ("GET", "/v1/recordings/abc/content", None),
        ("POST", "/v1/recordings/abc/retry", None),
        ("POST", "/v1/recordings/abc/stop", None),
        ("POST", "/v1/recordings/abc/youtube", {}),
        ("GET", "/v1/live-sources", None),
        ("GET", "/v1/civiccast-feeds", None),
        ("GET", "/v1/youtube-uploads", None),
        ("POST", "/v1/youtube-uploads/abc/retry", None),
        ("POST", "/v1/schedules", {}),
        ("GET", "/v1/schedules", None),
        ("POST", "/v1/schedules/abc/cancel", None),
        ("POST", "/v1/playouts", {}),
        ("GET", "/v1/playouts", None),
        ("GET", "/v1/playouts/abc", None),
        ("POST", "/v1/playouts/abc/approve", {}),
        ("POST", "/v1/playouts/abc/publish", {}),
        ("GET", "/v1/on-air", None),
        ("POST", "/v1/on-air/live", {}),
        ("POST", "/v1/on-air/return-to-schedule", None),
        ("GET", "/api/v1/agent/policy", None),
        ("PUT", "/api/v1/agent/policy", {}),
        ("GET", "/api/v1/agent/tokens", None),
        ("POST", "/api/v1/agent/tokens", {"name": "x", "scopes": ["read"]}),
        ("DELETE", "/api/v1/agent/tokens/tok-001", None),
        ("GET", "/api/v1/agent/audit", None),
        ("GET", "/openapi.json", None),
        ("GET", "/docs", None),
        ("GET", "/redoc", None),
        ("GET", "/favicon.ico", None),
        ("GET", "/docs/oauth2-redirect", None),
    ):
        response = agent_client.request(method, path, headers=agent_headers, json=payload)
        assert response.status_code == 403, f"{method} {path} returned {response.status_code}"
        assert response.json()["detail"] == "This operation requires a human operator session."
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["content-security-policy"] == (
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )

    # Discovery and public playback routes remain reachable with an agent Bearer token.
    for path in (
        "/health",
        "/robots.txt",
        "/llms.txt",
        "/api/v1/public/openapi.json",
        "/v1/public/playback/abc",
        "/v1/public/playback/abc/captions",
        "/v1/public/playback/abc/program",
    ):
        assert agent_client.get(path, headers=agent_headers).status_code == 200, path


def test_operator_requires_human_staff_session_in_default_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client("198.51.100.26")
    monkeypatch.delenv("TOWNLIGHT_STATION_STAFF_API_KEY", raising=False)
    unconfigured = client.get("/api/v1/agent/policy")
    assert unconfigured.status_code == 503
    assert "Staff API key auth is not configured." in unconfigured.text
    assert "TOWNLIGHT_STATION_STAFF_API_KEY" in unconfigured.text

    monkeypatch.setenv("TOWNLIGHT_STATION_STAFF_API_KEY", "test-only-key")
    missing = client.get("/api/v1/agent/policy")
    assert missing.status_code == 403
    assert missing.json()["detail"]["message"] == "Staff role required."

    wrong_role = client.get(
        "/api/v1/agent/policy",
        headers={
            "X-Townlight-Station-Staff-Key": "test-only-key",
            "X-Townlight-Station-Role": "viewer",
        },
    )
    assert wrong_role.status_code == 403
    assert wrong_role.json()["detail"]["message"] == "Staff role required."

    wrong_key = client.get(
        "/api/v1/agent/policy",
        headers={
            "X-Townlight-Station-Staff-Key": "not-the-key",
            "X-Townlight-Station-Role": "staff",
        },
    )
    assert wrong_key.status_code == 403
    assert wrong_key.json()["detail"]["message"] == "Staff API key is missing or invalid."

    # An agent Bearer token cannot administer Agent Access.
    agent_token_headers = {"Authorization": "Bearer tl_agent_not-a-real-token"}
    agent_policy = client.get("/api/v1/agent/policy", headers=agent_token_headers)
    assert agent_policy.status_code == 403
    assert agent_policy.json()["detail"] == "This operation requires a human operator session."

    allowed = client.get("/api/v1/agent/policy", headers=STAFF_HEADERS)
    assert allowed.status_code == 200
    assert allowed.json()["public_agents_enabled"] is True

    APP.dependency_overrides[require_agent_operator] = lambda: "override-operator"
    try:
        overridden = client.get("/api/v1/agent/policy")
        assert overridden.status_code == 200
    finally:
        APP.dependency_overrides.pop(require_agent_operator, None)


def test_env_policy_typo_fails_closed_and_sidecar_precedence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy = load_policy_from_env("TOWNLIGHT_STATION")
    assert policy.public_agents_enabled is True
    assert policy.ai_training_allowed is False
    assert policy.delegated_agents_enabled is False
    assert policy.rate_limit_per_minute == 60

    monkeypatch.setenv("TOWNLIGHT_STATION_PUBLIC_AGENTS_ENABLED", "tru")
    typo_policy = load_policy_from_env("TOWNLIGHT_STATION")
    assert typo_policy.public_agents_enabled is False

    override = tmp_path / "override.json"
    profile_root = tmp_path / "profile"
    monkeypatch.setenv("TOWNLIGHT_STATION_AGENT_ACCESS_PATH", str(override))
    monkeypatch.setenv("TOWNLIGHT_PROFILE_ROOT", str(profile_root))
    # When both are set, the explicit agent-access override wins.
    assert resolve_agent_access_path() == override

    monkeypatch.delenv("TOWNLIGHT_STATION_AGENT_ACCESS_PATH")
    assert (
        resolve_agent_access_path()
        == profile_root / "agent-access" / "townlight-station.json"
    )

    monkeypatch.delenv("TOWNLIGHT_PROFILE_ROOT")
    monkeypatch.setenv("TOWNLIGHT_STATION_TESTING", "1")
    testing_path = resolve_agent_access_path()
    assert testing_path.parent.name == "townlight-agent-access"
    assert testing_path.name.startswith("townlight-station-")

    monkeypatch.delenv("TOWNLIGHT_STATION_TESTING")
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    if os.name == "nt":
        assert resolve_agent_access_path().name == "townlight-station.json"


def test_mount_uses_townlight_station_env_prefix_for_default_policy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert ENV_PREFIX == "TOWNLIGHT_STATION"
    monkeypatch.setenv(
        "TOWNLIGHT_STATION_AGENT_ACCESS_PATH", str(tmp_path / "agent-access.json")
    )
    monkeypatch.setenv("TOWNLIGHT_STATION_PUBLIC_AGENTS_ENABLED", "false")
    monkeypatch.setenv("TOWNLIGHT_STATION_AI_TRAINING_ALLOWED", "true")
    monkeypatch.setenv("TOWNLIGHT_STATION_DELEGATED_AGENTS_ENABLED", "true")
    monkeypatch.setenv("TOWNLIGHT_STATION_AGENT_RATE_LIMIT_PER_MINUTE", "17")

    fresh_app = FastAPI()
    store = mount_station_agent_ready(fresh_app)
    policy = store.policy()
    assert policy.public_agents_enabled is False
    assert policy.ai_training_allowed is True
    assert policy.delegated_agents_enabled is True
    assert policy.rate_limit_per_minute == 17

    # A different prefix must not pick up TOWNLIGHT_STATION_* values.
    other = load_policy_from_env("OTHER_MODULE")
    assert other.public_agents_enabled is True
    assert other.ai_training_allowed is False
    assert other.delegated_agents_enabled is False
    assert other.rate_limit_per_minute == 60


def test_root_path_prefix_enforces_public_policy_and_mcp() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=STAFF_HEADERS,
        json={"name": "root-path-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201, minted.text
    token = minted.json()["bearer_token"]
    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"delegated_agents_enabled": True, "public_agents_enabled": False},
    )
    assert enabled.status_code == 200

    prefixed = TestClient(APP, client=("198.51.100.30", 50000), root_path="/station")
    off_playback = prefixed.get("/station/v1/public/playback/abc")
    assert off_playback.status_code == 403
    assert off_playback.json()["error"]["code"] == "public_agents_disabled"

    mcp = prefixed.post(
        "/station/api/v1/agent/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert mcp.status_code == 200, mcp.text
    assert {tool["name"] for tool in mcp.json()["result"]["tools"]} == {"station_health"}


def test_trusted_proxy_isolates_resident_public_rate_limit_buckets() -> None:
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    operator_client = _operator_client()
    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"rate_limit_per_minute": 1},
    )
    assert policy.status_code == 200

    proxied = ProxyHeadersMiddleware(APP, trusted_hosts=["172.30.0.1"])
    gateway_client = TestClient(proxied, client=("172.30.0.1", 50000))
    resident_a = gateway_client.get(
        "/llms.txt",
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert resident_a.status_code == 200
    resident_b = gateway_client.get(
        "/llms.txt",
        headers={"X-Forwarded-For": "203.0.113.11"},
    )
    assert resident_b.status_code == 200
    resident_a_again = gateway_client.get(
        "/llms.txt",
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert resident_a_again.status_code == 429
    assert resident_a_again.json()["error"]["code"] == "public_rate_limited"

    # The separate playback bucket is not consumed by discovery traffic.
    resident_a_playback = gateway_client.get(
        "/v1/public/playback/abc",
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert resident_a_playback.status_code == 200

    # An untrusted peer cannot rotate X-Forwarded-For to get fresh buckets.
    untrusted = TestClient(proxied, client=("198.51.100.40", 50000))
    first = untrusted.get(
        "/llms.txt",
        headers={"X-Forwarded-For": "203.0.113.20"},
    )
    assert first.status_code == 200
    second = untrusted.get(
        "/llms.txt",
        headers={"X-Forwarded-For": "203.0.113.21"},
    )
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "public_rate_limited"


def test_trailing_newline_path_cannot_bypass_public_policy_or_rate_limit() -> None:
    operator_client = _operator_client()
    off = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"public_agents_enabled": False},
    )
    assert off.status_code == 200

    client = _client("198.51.100.41")
    for path in (
        "/v1/public/playback/abc%0A",
        "/v1/public/playback/abc/captions%0A",
        "/llms.txt%0A",
        "/api/v1/public/openapi.json%0A",
    ):
        response = client.get(path)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "public_agents_disabled"

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"public_agents_enabled": True, "rate_limit_per_minute": 1},
    )
    assert enabled.status_code == 200
    APP.state.public_rate_limiter.reset()
    APP.state.playback_rate_limiter.reset()

    limited_client = _client("198.51.100.42")
    for _ in range(10):
        allowed = limited_client.get("/v1/public/playback/abc%0A")
        assert allowed.status_code in {200, 404}, allowed.text
    limited = limited_client.get("/v1/public/playback/abc%0A")
    assert limited.status_code == 429, limited.text
    assert limited.json()["error"]["code"] == "public_rate_limited"

    other = _client("198.51.100.43")
    first_llms = other.get("/llms.txt%0A")
    assert first_llms.status_code in {200, 404}, first_llms.text
    second_llms = other.get("/llms.txt%0A")
    assert second_llms.status_code == 429
    assert second_llms.json()["error"]["code"] == "public_rate_limited"


def test_trailing_slash_root_path_enforces_public_policy_rate_limit_and_mcp() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=STAFF_HEADERS,
        json={"name": "trailing-slash-root-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201, minted.text
    token = minted.json()["bearer_token"]
    off = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"delegated_agents_enabled": True, "public_agents_enabled": False},
    )
    assert off.status_code == 200

    prefixed = TestClient(APP, client=("198.51.100.31", 50000), root_path="/station/")
    for path in (
        "/station//v1/public/playback/abc",
        "/station//llms.txt",
        "/station//api/v1/public/openapi.json",
    ):
        response = prefixed.get(path)
        assert response.status_code == 403, (path, response.text)
        assert response.json()["error"]["code"] == "public_agents_disabled"

    mcp = prefixed.post(
        "/station//api/v1/agent/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert mcp.status_code == 200, mcp.text
    assert {tool["name"] for tool in mcp.json()["result"]["tools"]} == {"station_health"}

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"public_agents_enabled": True, "rate_limit_per_minute": 1},
    )
    assert enabled.status_code == 200
    APP.state.public_rate_limiter.reset()
    APP.state.playback_rate_limiter.reset()
    limited = TestClient(APP, client=("198.51.100.32", 50000), root_path="/station/")
    for _ in range(10):
        allowed = limited.get("/station//v1/public/playback/abc")
        assert allowed.status_code == 200, allowed.text
    blocked = limited.get("/station//v1/public/playback/abc")
    assert blocked.status_code == 429, blocked.text
    assert blocked.json()["error"]["code"] == "public_rate_limited"


def test_odd_root_path_values_enforce_public_policy_and_rate_limit() -> None:
    operator_client = _operator_client()
    off = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"public_agents_enabled": False},
    )
    assert off.status_code == 200

    for index, root_path in enumerate(("station", "station/", "//station", "/a//b")):
        wrapped = _UvicornRootPath(APP, root_path)
        client = TestClient(wrapped, client=(f"198.51.100.{60 + index}", 50000))
        for path in ("/v1/public/playback/abc", "/v1/public/playback/abc/captions", "/llms.txt"):
            response = client.get(path)
            assert response.status_code == 403, (root_path, path, response.text)
            assert response.json()["error"]["code"] == "public_agents_disabled"

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=STAFF_HEADERS,
        json={"public_agents_enabled": True, "rate_limit_per_minute": 1},
    )
    assert enabled.status_code == 200
    for index, root_path in enumerate(("station", "station/", "//station", "/a//b")):
        APP.state.public_rate_limiter.reset()
        APP.state.playback_rate_limiter.reset()
        wrapped = _UvicornRootPath(APP, root_path)
        client = TestClient(wrapped, client=(f"198.51.100.{70 + index}", 50000))
        for _ in range(10):
            allowed = client.get("/v1/public/playback/abc")
            assert allowed.status_code == 200, (root_path, allowed.text)
        blocked = client.get("/v1/public/playback/abc")
        assert blocked.status_code == 429, (root_path, blocked.text)
        assert blocked.json()["error"]["code"] == "public_rate_limited"


def test_route_truth_public_routes_match_station_source() -> None:
    source_routes = _source_routes()
    assert set(PUBLIC_ROUTES) <= source_routes, set(PUBLIC_ROUTES) - source_routes
    for route in source_routes:
        if route in PUBLIC_ROUTES:
            assert is_public_agent_read_path(route), route
        else:
            assert not is_public_agent_read_path(route), f"staff route exposed as public: {route}"


def test_tests_use_isolated_agent_access_path_not_real_profile(tmp_path: Path) -> None:
    store = APP.state.agent_access_store
    resolved = store._path.resolve()
    assert resolved.is_relative_to(tmp_path.resolve())
    assert resolved == resolve_agent_access_path().resolve()
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA") or str(
            Path.home() / "AppData" / "Local"
        )
        real_profile = (
            Path(local_app_data) / "CivicSuite" / "agent-access" / "townlight-station.json"
        )
        assert resolved != real_profile.resolve()


def test_create_app_mounts_agent_ready_and_serves_real_health_and_media_types(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from types import SimpleNamespace

    from townlight_station import api

    class _FakeEngine:
        def dispose(self) -> None:
            return None

    class _FakeStore:
        fail_ready = False

        def __init__(self, database_url: str) -> None:
            self.database_url = database_url
            self.engine = _FakeEngine()

        def ready(self) -> None:
            if type(self).fail_ready:
                raise RuntimeError("database down")
            return None

    monkeypatch.setattr(api, "Store", _FakeStore)
    settings = SimpleNamespace(
        data=tmp_path,
        database_url="postgresql+psycopg2://station:secret@127.0.0.1:15435/townlight_station",
        suite_url="http://127.0.0.1:8756",
        initialize_storage=lambda: None,
        verify_media=lambda: "0" * 40,
    )
    app = api.create_app(settings)
    paths = {getattr(route, "path", None) for route in app.router.routes}
    for expected in (
        "/robots.txt",
        "/llms.txt",
        "/api/v1/public/openapi.json",
        "/api/v1/agent/policy",
        "/api/v1/agent/tokens",
        "/api/v1/agent/audit",
        "/api/v1/agent/mcp",
        "/health",
        "/v1/public/playback/{identity}",
        "/v1/public/playback/{identity}/captions",
        "/v1/public/playback/{identity}/program",
    ):
        assert expected in paths, expected
    assert app.state.agent_access_store is not None
    assert app.state.public_rate_limiter is not None
    assert app.state.playback_rate_limiter is not None

    client = TestClient(app, client=("198.51.100.90", 50000))
    health = client.get("/health")
    assert health.status_code == 200
    payload = health.json()
    assert set(payload) == {"product", "ready", "instance"}
    assert payload["product"] == "townlight-station"
    assert payload["ready"] is True
    assert payload["instance"].startswith("Townlight Station ")
    assert "version" not in payload

    (tmp_path / "settings.json").write_text("{}", encoding="utf-8")
    not_ready = client.get("/health")
    assert not_ready.status_code == 503
    assert "Recorder background supervisor is not ready" in not_ready.text
    assert not_ready.headers["cache-control"] == "no-store"
    assert not_ready.headers["content-security-policy"] == (
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    (tmp_path / "settings.json").unlink()
    _FakeStore.fail_ready = True
    db_down = client.get("/health")
    assert db_down.status_code == 503
    assert "Recorder database is not ready" in db_down.text
    assert db_down.headers["cache-control"] == "no-store"
    assert db_down.headers["content-security-policy"] == (
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    _FakeStore.fail_ready = False

    public_openapi = client.get("/api/v1/public/openapi.json")
    assert public_openapi.status_code == 200
    schema = public_openapi.json()
    playback_content = schema["paths"]["/v1/public/playback/{identity}"]["get"]["responses"][
        "200"
    ]["content"]
    assert set(playback_content) == {"video/mp4"}
    captions_content = schema["paths"]["/v1/public/playback/{identity}/captions"]["get"][
        "responses"
    ]["200"]["content"]
    assert set(captions_content) == {"text/vtt"}
    program_content = schema["paths"]["/v1/public/playback/{identity}/program"]["get"][
        "responses"
    ]["200"]["content"]
    assert set(program_content) == {"video/mp2t"}
    health_content = schema["paths"]["/health"]["get"]["responses"]["200"]["content"]
    assert set(health_content) == {"application/json"}
