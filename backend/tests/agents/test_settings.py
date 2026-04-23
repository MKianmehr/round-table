"""AgentSettings parser — model_settings JSON contract."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.agents.settings import AgentSettings


def test_defaults_when_empty():
    s = AgentSettings.from_dict({})
    assert s.temperature == 0.7
    assert s.max_tokens is None
    assert s.is_deep is False
    assert s.memory_enabled is True
    assert s.priority == 0
    assert s.thinking_budget is None


def test_overrides_round_trip():
    payload = {
        "temperature": 0.2,
        "max_tokens": 4096,
        "is_deep": True,
        "memory_enabled": False,
        "priority": 5,
        "thinking_budget": 2048,
    }
    s = AgentSettings.from_dict(payload)
    dumped = s.model_dump()
    for k, v in payload.items():
        assert dumped[k] == v


def test_thinking_budget_minimum_enforced():
    with pytest.raises(ValidationError):
        AgentSettings.from_dict({"thinking_budget": 512})


def test_thinking_budget_must_fit_under_max_tokens():
    with pytest.raises(ValidationError):
        AgentSettings.from_dict({"thinking_budget": 4096, "max_tokens": 2048})


def test_thinking_budget_alone_is_ok():
    s = AgentSettings.from_dict({"thinking_budget": 4096})
    assert s.thinking_budget == 4096


def test_temperature_bounds():
    AgentSettings.from_dict({"temperature": 0.0})
    AgentSettings.from_dict({"temperature": 2.0})
    with pytest.raises(ValidationError):
        AgentSettings.from_dict({"temperature": 2.5})


def test_unknown_fields_silently_dropped():
    s = AgentSettings.from_dict({"temperature": 0.5, "unknown_key": "x"})
    assert s.temperature == 0.5
    assert "unknown_key" not in s.model_dump()


def test_from_agent_handles_none_settings():
    class _A:
        model_settings = None

    s = AgentSettings.from_agent(_A())  # type: ignore[arg-type]
    assert s.temperature == 0.7
