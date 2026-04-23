"""The authoritative parser for ``Agent.model_settings``.

``Agent.model_settings`` is a JSON dict on the DB row — see the schema
implications in ``src/agents/models.py``. Rather than scatter .get() calls
across the orchestrator + factory + CRUD, we parse once with this Pydantic
model and let validators / defaults enforce the contract.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from src.agents.models import Agent


class AgentSettings(BaseModel):
    """Documented defaults per spec:

    - ``temperature`` (default 0.7) — chat model temperature.
    - ``max_tokens`` (default None) — response token cap.
    - ``is_deep`` (default False) — if True, build with ``create_deep_agent``.
    - ``memory_enabled`` (default True) — include recall/save memory tools.
    - ``priority`` (default 0) — sort key for ordered round-table mode (desc).
    - ``thinking_budget`` (default None) — Anthropic extended thinking budget
      in tokens; ignored for non-Anthropic providers.
    """

    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1)
    is_deep: bool = False
    memory_enabled: bool = True
    priority: int = 0
    thinking_budget: int | None = Field(default=None, ge=1024)

    @model_validator(mode="after")
    def _check_thinking(self) -> AgentSettings:
        # thinking requires a generous max_tokens budget OR no cap at all.
        # (Anthropic rejects thinking with max_tokens < thinking_budget.)
        if (
            self.thinking_budget is not None
            and self.max_tokens is not None
            and self.max_tokens <= self.thinking_budget
        ):
            raise ValueError("max_tokens must exceed thinking_budget when both are set")
        return self

    @classmethod
    def from_agent(cls, agent: Agent) -> AgentSettings:
        return cls.model_validate(agent.model_settings or {})

    @classmethod
    def from_dict(cls, data: dict | None) -> AgentSettings:
        return cls.model_validate(data or {})
