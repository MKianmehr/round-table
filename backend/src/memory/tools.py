"""Agent-facing memory tools.

These are LangChain ``@tool``-decorated callables. They are bound per agent
instance (the factory closes over ``store``, ``user_id``, ``agent_id``, and
``thread_id``) so they don't need to live in global state.

Only emitted to an agent when ``AgentSettings.memory_enabled`` is True.

The ``recall`` tool also emits a transient ``data-memory`` UI part via
``get_stream_writer`` so the frontend can show a "Memories recalled (N)"
chip. Writes surface through LangChain's normal tool flow (the adapter
translates tool call events into ``tool-input-*``/``tool-output-*`` parts
— see TODO at the top of ``src/chat/streaming/adapter.py``).
"""

from __future__ import annotations

import logging
import uuid
from typing import Literal

from langchain_core.tools import BaseTool, tool
from langgraph.config import get_stream_writer
from langgraph.store.base import BaseStore

from src.memory.namespaces import agent_episodic, agent_prefs, shared_profile
from src.memory.reader import recall as reader_recall
from src.memory.schema import memory_value
from src.memory.writer import save_memory

logger = logging.getLogger(__name__)


def build_memory_tools(
    store: BaseStore,
    *,
    user_id: uuid.UUID,
    agent_id: uuid.UUID,
    thread_id: uuid.UUID,
) -> list[BaseTool]:
    """Return the trio of memory tools closed over per-run identifiers."""

    @tool
    async def recall(query: str) -> str:
        """Recall relevant memories (shared user profile + your own private notes).

        Args:
            query: Free-text description of what you want to remember.
        """
        lines = await reader_recall(store, user_id, agent_id, query)
        count = len(lines)
        try:
            writer = get_stream_writer()
            writer(
                {
                    "type": "memory_recall",
                    "kind": "recall",
                    "agent_id": str(agent_id),
                    "count": count,
                }
            )
        except Exception:
            # get_stream_writer is a no-op outside astream — tool still usable.
            logger.debug("recall: no stream writer (ok outside astream)")
        if not lines:
            return "(no relevant memories)"
        return "\n".join(lines)

    @tool
    async def save_shared_user_fact(text: str, category: str = "general") -> str:
        """Persist a durable fact about the user. Visible to every agent the user owns.

        Use sparingly — only for stable user-level facts (name, preferences,
        work context). Avoid ephemeral or session-specific details.
        """
        value = memory_value(
            text, category=category, source="tool", thread_id=str(thread_id)
        )
        key = await save_memory(store, shared_profile(user_id), value)
        return f"saved shared fact ({key[:8]})"

    @tool
    async def save_private_memory(
        text: str, kind: Literal["episodic", "prefs"] = "episodic"
    ) -> str:
        """Persist a private memory (episodic or preferences) visible only to this agent.

        - ``episodic``: past conversation context, user statements in this thread.
        - ``prefs``: how this agent should behave for this user.
        """
        ns = (
            agent_episodic(user_id, agent_id)
            if kind == "episodic"
            else agent_prefs(user_id, agent_id)
        )
        value = memory_value(
            text, category=kind, source="tool", thread_id=str(thread_id)
        )
        key = await save_memory(store, ns, value)
        return f"saved {kind} memory ({key[:8]})"

    return [recall, save_shared_user_fact, save_private_memory]
