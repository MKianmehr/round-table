"""Pydantic schemas for memory values + graph runtime context."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TypedDict

from pydantic import BaseModel, Field


def _now_utc() -> datetime:
    return datetime.now(UTC)


class MemoryValue(BaseModel):
    """The ``value`` payload stored in the LangGraph Store.

    ``embed_model`` is captured at write time so a future re-embed migration
    can rewrite vectors without re-inferring the model that produced them.
    """

    text: str = Field(min_length=1, max_length=4000)
    category: str = Field(default="general", max_length=64)
    source: str = Field(default="chat", max_length=64)
    thread_id: str | None = None
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    embed_model: str = ""
    created_at: datetime = Field(default_factory=_now_utc)


def memory_value(
    text: str,
    *,
    category: str = "general",
    source: str = "chat",
    thread_id: str | None = None,
    confidence: float = 0.8,
) -> MemoryValue:
    """Construct a ``MemoryValue`` with consistent kwargs across writers."""
    return MemoryValue(
        text=text,
        category=category,
        source=source,
        thread_id=thread_id,
        confidence=confidence,
    )


class MemoryContext(TypedDict):
    """Passed as ``context_schema`` to ``create_agent`` / ``create_deep_agent``.

    Available inside memory tools and middleware via LangGraph's ``Runtime``.
    All values are stringified at the boundary because LangGraph configurable
    keys must be JSON-safe.
    """

    user_id: str
    agent_id: str
    thread_id: str
    memory_enabled: bool
