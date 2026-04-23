"""Agent runtime factory.

``build_agent_runtime(agent, *, resources)`` turns a DB ``Agent`` row into a
compiled LangGraph runtime ready to take a turn. Responsibilities:

- Parse ``agent.model_settings`` via the authoritative ``AgentSettings`` model.
- Build the LLM from the agent's ``LLMCredential`` (eager-loaded by the caller).
- Resolve the agent's named tools from ``TOOL_REGISTRY``.
- When ``settings.memory_enabled``, append the three memory tools closed over
  ``(user_id, agent_id, thread_id)``.
- Build the compiled graph with ``create_deep_agent`` (if ``is_deep``) or
  ``create_agent`` + ``SummarizationMiddleware`` otherwise.

The caller (chat router) is responsible for eager-loading
``selectinload(Agent.llm_credential)`` before handing the row to this module —
N+1 queries on the chat hot path are forbidden.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage

from src.agents.models import Agent
from src.agents.settings import AgentSettings
from src.llm.factory import build_chat_model
from src.llm.models import LLMProvider
from src.llm.tools import resolve_tools
from src.memory.schema import MemoryContext
from src.memory.tools import build_memory_tools

if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph

    from src.core.resources import Resources

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AgentRuntime:
    """Compiled runtime + the metadata the orchestrator needs per step."""

    agent_id: uuid.UUID
    name: str
    priority: int
    memory_enabled: bool
    graph: CompiledStateGraph


def build_agent_runtime(
    agent: Agent,
    *,
    resources: Resources,
    user_id: uuid.UUID,
    thread_id: uuid.UUID,
    summarizer: BaseChatModel | None,
) -> AgentRuntime:
    """Assemble a compiled agent runtime for one request.

    ``summarizer`` is the user's memory-credential LLM, shared across every
    runtime built in the same request. If None (user has no credentials),
    ``SummarizationMiddleware`` is simply not installed.
    """
    settings = AgentSettings.from_agent(agent)

    model = build_chat_model(
        agent.llm_credential,
        agent.model_name,
        settings,
        tags=[f"agent:{agent.id}"],
    )

    tools = resolve_tools(agent.tools or [])
    # Memory tools need the Store; if it's disabled (no embeddings key)
    # the agent simply runs without recall/save_memory.
    if settings.memory_enabled and resources.store is not None:
        tools = [
            *tools,
            *build_memory_tools(
                resources.store,
                user_id=user_id,
                agent_id=agent.id,
                thread_id=thread_id,
            ),
        ]

    middleware = []
    if summarizer is not None:
        # Compresses the agent's internal scratch when context hits 70% full.
        middleware.append(
            SummarizationMiddleware(
                model=summarizer,
                trigger=("fraction", 0.7),
                keep=("messages", 20),
            )
        )
    # Anthropic prompt caching — no-op for non-Anthropic models.
    if agent.llm_credential.provider == LLMProvider.ANTHROPIC:
        middleware.append(AnthropicPromptCachingMiddleware(ttl="5m"))

    if settings.is_deep:
        from deepagents import create_deep_agent

        graph = create_deep_agent(
            model=model,
            tools=tools,
            system_prompt=agent.system_prompt,
            middleware=middleware,
            store=resources.store,
            checkpointer=resources.checkpointer,
            context_schema=MemoryContext,
            name=str(agent.id),
        )
    else:
        graph = create_agent(
            model,
            tools,
            system_prompt=SystemMessage(content=agent.system_prompt),
            middleware=middleware,
            store=resources.store,
            checkpointer=resources.checkpointer,
            context_schema=MemoryContext,
            name=str(agent.id),
        )

    return AgentRuntime(
        agent_id=agent.id,
        name=agent.name,
        priority=settings.priority,
        memory_enabled=settings.memory_enabled,
        graph=graph,
    )
