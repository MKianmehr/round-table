from __future__ import annotations

import logging
from typing import cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langgraph.graph import END
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from src.agents.factory import AgentRuntime
from src.graphs.round_table.prompts import SUPERVISOR_SYSTEM, SUPERVISOR_USER
from src.graphs.round_table.state import RTContext, RTState

logger = logging.getLogger(__name__)


class SupervisorDecision(BaseModel):
    agent_ids: list[str] = Field(
        description="List of agent UUIDs in the order they should speak"
    )


async def router(state: RTState, runtime: Runtime[RTContext]) -> Command:
    """Pick the next speaker; rebuild the queue between rounds until exhausted."""
    queue = list(state.get("queue") or [])
    rounds_left = int(state.get("rounds_left", 0))
    mode = state.get("mode", "ordered")
    runtimes = runtime.context["runtimes"]
    summarizer = runtime.context["summarizer"]

    if not queue and rounds_left > 0:
        rounds_left -= 1
        queue = await _build_round_queue(
            runtimes, mode, state.get("messages") or [], summarizer
        )

    if not queue and rounds_left == 0:
        return Command(goto=END)

    return Command(
        goto="compress",
        update={"queue": queue, "rounds_left": rounds_left},
    )


async def _build_round_queue(
    runtimes: list[AgentRuntime],
    mode: str,
    messages: list[BaseMessage],
    summarizer: BaseChatModel | None,
) -> list[str]:
    # Supervised mode needs the summarizer LLM; fall back to ordered if the
    # user has no memory credential (summarizer is None).
    if mode == "supervised" and summarizer is not None:
        try:
            return await _supervised_queue(runtimes, messages, summarizer)
        except Exception:
            logger.exception("Supervised router failed; falling back to ordered")
    sorted_runtimes = sorted(
        enumerate(runtimes), key=lambda pair: (-pair[1].priority, pair[0])
    )
    return [str(rt.agent_id) for _, rt in sorted_runtimes]


async def _supervised_queue(
    runtimes: list[AgentRuntime],
    messages: list[BaseMessage],
    summarizer: BaseChatModel,
) -> list[str]:
    """Ask a small LLM who should speak next and in what order.

    Returns a queue of agent IDs for the next round.
    """
    roster = "\n".join(
        f"- {rt.name} (id={rt.agent_id}, priority={rt.priority})" for rt in runtimes
    )

    recent_msgs = [
        m for m in messages if getattr(m, "type", "") in ("human", "ai", "system")
    ][-5:]
    last_text = "\n".join(
        f"{getattr(m, 'name', '') or getattr(m, 'type', '')}: {str(getattr(m, 'content', ''))[:500]}"
        for m in recent_msgs
    )
    if not last_text:
        last_text = "No previous context."

    llm = summarizer.with_structured_output(SupervisorDecision)
    decision = cast(
        SupervisorDecision,
        await llm.ainvoke(
            [
                ("system", SUPERVISOR_SYSTEM),
                ("user", SUPERVISOR_USER.format(roster=roster, last_text=last_text)),
            ]
        ),
    )

    valid_ids = [str(rt.agent_id) for rt in runtimes]
    ordered_ids = [aid for aid in decision.agent_ids if aid in valid_ids]
    missing_ids = [aid for aid in valid_ids if aid not in ordered_ids]

    return ordered_ids + missing_ids
