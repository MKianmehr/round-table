from __future__ import annotations

from langchain_core.messages import AIMessage, BaseMessage
from langgraph.config import get_config, get_stream_writer
from langgraph.runtime import Runtime

from src.agents.factory import AgentRuntime
from src.graphs.round_table.state import RTContext, RTState


async def speak(state: RTState, runtime: Runtime[RTContext]) -> dict:
    """One agent's turn.

    Passes a derived ``sub_config`` to the subgraph's ``ainvoke`` so that the
    outer ``astream(stream_mode=["messages","custom"], subgraphs=True)`` in
    the streaming adapter receives the subgraph's LLM tokens automatically.
    """
    queue = list(state.get("queue") or [])
    if not queue:
        return {}
    agent_id_str, *rest = queue
    runtimes: list[AgentRuntime] = runtime.context["runtimes"]
    speaker = next((rt for rt in runtimes if str(rt.agent_id) == agent_id_str), None)
    if speaker is None:
        return {"queue": rest}

    parent_config = get_config() or {}

    writer = get_stream_writer()
    writer(
        {
            "type": "agent_start",
            "agent_id": str(speaker.agent_id),
            "agent_name": speaker.name,
        }
    )

    try:
        # Per-agent thread scope: each speaker's scratchpad is keyed by
        # (thread_id, agent_id) so rounds don't collide.
        sub_config = {
            **parent_config,
            "configurable": {
                **(parent_config.get("configurable") or {}),
                "thread_id": f"{state.get('thread_id')}:{speaker.agent_id}",
            },
        }
        ctx = {
            "user_id": str(state.get("user_id") or ""),
            "agent_id": str(speaker.agent_id),
            "thread_id": str(state.get("thread_id") or ""),
            "memory_enabled": speaker.memory_enabled,
        }
        input_messages = state.get("messages") or []
        input_ids = {
            getattr(m, "id", None) for m in input_messages if getattr(m, "id", None)
        }

        result = await speaker.graph.ainvoke(
            {"messages": input_messages},
            config=sub_config,
            context=ctx,
        )
        new_messages = list(result.get("messages") or [])
        emitted: list[BaseMessage] = [
            m
            for m in new_messages
            if not getattr(m, "id", None) or getattr(m, "id", None) not in input_ids
        ]

        # Brand emitted AIMessages with the agent's name + id via
        # ``model_copy`` so fields like ``tool_calls``, ``tool_call_chunks``,
        # ``response_metadata``, ``usage_metadata``, and ``id`` are preserved.
        # Reconstructing with AIMessage(...) would drop tool_calls and leave
        # any following ToolMessage orphaned (OpenAI rejects such sequences).
        branded: list[BaseMessage] = []
        for msg in emitted:
            if isinstance(msg, AIMessage):
                branded.append(
                    msg.model_copy(
                        update={
                            "name": speaker.name,
                            "additional_kwargs": {
                                **msg.additional_kwargs,
                                "agent_id": str(speaker.agent_id),
                            },
                        }
                    )
                )
            else:
                branded.append(msg)

        return {"queue": rest, "messages": branded}
    finally:
        writer(
            {
                "type": "agent_end",
                "agent_id": str(speaker.agent_id),
                "agent_name": speaker.name,
            }
        )
