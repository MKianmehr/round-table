from __future__ import annotations

import uuid
from typing import Annotated, Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

from src.agents.factory import AgentRuntime


class RTState(TypedDict, total=False):
    """Round-table shared state."""

    messages: Annotated[list[BaseMessage], add_messages]
    queue: list[str]  # agent_id as str
    rounds_left: int
    mode: Literal["ordered", "supervised"]
    user_id: str
    thread_id: str


class RTContext(TypedDict):
    """Ephemeral per-run context. Accessed inside nodes via
    ``runtime.context`` (``langgraph.runtime.Runtime[RTContext]``).
    """

    runtimes: list[AgentRuntime]
    summarizer: BaseChatModel | None


def initial_state(
    *,
    new_messages: list[BaseMessage],
    max_rounds: int,
    mode: Literal["ordered", "supervised"],
    user_id: uuid.UUID,
    thread_id: uuid.UUID,
) -> RTState:
    """Build the per-turn input payload.

    ``new_messages`` is ONLY the new messages to append this turn (typically
    a single ``HumanMessage``). The checkpointer restores the prior
    transcript keyed by ``thread_id`` in config; the ``add_messages``
    reducer appends ``new_messages`` on top. ``chat_messages`` in Postgres
    is a parallel display mirror — not replayed into graph state here.
    """
    return {
        "messages": new_messages,
        "queue": [],
        "rounds_left": max_rounds,
        "mode": mode,
        "user_id": str(user_id),
        "thread_id": str(thread_id),
    }


def make_context(
    *,
    runtimes: list[AgentRuntime],
    summarizer: BaseChatModel | None,
) -> RTContext:
    return {"runtimes": runtimes, "summarizer": summarizer}
