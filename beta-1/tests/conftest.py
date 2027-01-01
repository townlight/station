# SPDX-License-Identifier: Apache-2.0
"""Test isolation for Townlight Station Agent-Ready state and environment."""

from __future__ import annotations

import uuid
from typing import Any

import pytest

_ENV_KEYS = (
    "TOWNLIGHT_PROFILE_ROOT",
    "TOWNLIGHT_STATION_AGENT_ACCESS_PATH",
    "TOWNLIGHT_STATION_TESTING",
    "TOWNLIGHT_STATION_STAFF_API_KEY",
    "TOWNLIGHT_STATION_PUBLIC_AGENTS_ENABLED",
    "TOWNLIGHT_STATION_AI_TRAINING_ALLOWED",
    "TOWNLIGHT_STATION_DELEGATED_AGENTS_ENABLED",
    "TOWNLIGHT_STATION_AGENT_RATE_LIMIT_PER_MINUTE",
)


@pytest.fixture(autouse=True)
def _isolated_agent_ready_env(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    access_path = tmp_path / f"agent-access-{uuid.uuid4().hex[:8]}.json"
    monkeypatch.setenv("TOWNLIGHT_STATION_TESTING", "1")
    monkeypatch.setenv("TOWNLIGHT_STATION_AGENT_ACCESS_PATH", str(access_path))
    yield
