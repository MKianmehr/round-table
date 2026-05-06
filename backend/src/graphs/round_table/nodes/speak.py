from __future__ import annotations

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.config import get_config, get_stream_writer
from langgraph.runtime import Runtime
from langgraph.types import Command

from src.agents.factory import AgentRuntime
from src.graphs.round_table.state import RTContext, RTState


async def speak(state: RTState, runtime: Runtime[RTContext]) -> Command:
    """One agent's turn.

    Passes a derived ``sub_config`` to the subgraph's ``ainvoke`` so that the
    outer ``astream(stream_mode=["messages","custom"], subgraphs=True)`` in
    the streaming adapter receives the subgraph's LLM tokens automatically.
    """
    queue = list(state.get("queue") or [])
    if not queue:
        return Command(goto="router")
    agent_id_str, *rest = queue
    runtimes: list[AgentRuntime] = runtime.context["runtimes"]
    speaker = next((rt for rt in runtimes if str(rt.agent_id) == agent_id_str), None)
    if speaker is None:
        return Command(goto="router", update={"queue": rest})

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
        transcript = state.get("messages") or []
        input_messages = _rewrite_for_speaker(transcript, str(speaker.agent_id))
        other_names = [rt.name for rt in runtimes if rt.agent_id != speaker.agent_id]
        prior_speakers = _collect_prior_speaker_names(transcript, str(speaker.agent_id))
        brief = _round_table_brief(str(speaker.agent_id), other_names, prior_speakers)
        if brief is not None:
            input_messages = [brief, *input_messages]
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

        return Command(goto="router", update={"queue": rest, "messages": branded})
    finally:
        writer(
            {
                "type": "agent_end",
                "agent_id": str(speaker.agent_id),
                "agent_name": speaker.name,
            }
        )


def _rewrite_for_speaker(
    messages: list[BaseMessage], current_agent_id: str
) -> list[BaseMessage]:
    """Reshape the shared transcript into a per-speaker view.

    Other agents' ``AIMessage``s are flipped to ``HumanMessage(content="[Name]:
    ...")`` so the speaker's LLM treats them as a third party's turn, not as
    its own prior output. Rewritten ids are deterministic (``rt-xfm-{orig.id}``)
    so that on subsequent rounds the speaker's per-agent checkpoint dedupes
    them via ``add_messages`` instead of piling up duplicates. Tool-call
    plumbing belonging to other agents is stripped — leaking another agent's
    tool_call_id/ToolMessage pair into this speaker's context would confuse
    provider APIs that enforce strict tool-call pairing.
    """
    out: list[BaseMessage] = []
    kept_tool_call_ids: set[str] = set()

    for m in messages:
        if isinstance(m, AIMessage):
            msg_agent_id = str(m.additional_kwargs.get("agent_id") or "")
            is_current = bool(current_agent_id) and msg_agent_id == current_agent_id
            if is_current:
                out.append(m)
                for call in getattr(m, "tool_calls", None) or ():
                    cid = (
                        call.get("id")
                        if isinstance(call, dict)
                        else getattr(call, "id", None)
                    )
                    if cid:
                        kept_tool_call_ids.add(str(cid))
            else:
                text = _extract_ai_text(m)
                if not text:
                    continue
                name = getattr(m, "name", None) or "Agent"
                orig_id = getattr(m, "id", None)
                kwargs: dict = {"content": f"[{name}]: {text}"}
                if orig_id:
                    kwargs["id"] = f"rt-xfm-{orig_id}"
                out.append(HumanMessage(**kwargs))
        elif isinstance(m, ToolMessage):
            tool_call_id = getattr(m, "tool_call_id", None)
            if tool_call_id and str(tool_call_id) in kept_tool_call_ids:
                out.append(m)
        else:
            out.append(m)

    return out


def _collect_prior_speaker_names(
    transcript: list[BaseMessage], current_agent_id: str
) -> list[str]:
    """Unique names of other agents who have already spoken, in first-spoke order.

    Used to construct a position-aware brief: a speaker who already has
    predecessors gets strict rules about acknowledging them by name and not
    restating, while a first speaker gets a lighter framing.
    """
    seen: set[str] = set()
    names: list[str] = []
    for m in transcript:
        if not isinstance(m, AIMessage):
            continue
        msg_agent_id = str(m.additional_kwargs.get("agent_id") or "")
        if not msg_agent_id or msg_agent_id == current_agent_id:
            continue
        if msg_agent_id in seen:
            continue
        seen.add(msg_agent_id)
        names.append(getattr(m, "name", None) or "Agent")
    return names


def _round_table_brief(
    speaker_agent_id: str,
    other_agent_names: list[str],
    prior_speaker_names: list[str],
) -> SystemMessage | None:
    """A per-turn system note that tells the speaker it's in a round-table.

    Position-aware: a first speaker gets light framing, later speakers get
    strict imperative rules naming their predecessors. Each agent's baked-in
    ``agent.system_prompt`` (from ``create_agent`` at factory time) gives it
    its persona but knows nothing about the other agents — without this note
    the LLM doesn't realise ``[Name]:`` tags are other speakers and tends to
    either ignore prior content, duplicate it in its own voice, or parrot
    another agent's questions.

    Returns ``None`` for a solo round-table. Stable id
    (``rt-brief-{agent_id}``) so that when the same speaker takes another
    turn, ``add_messages``' "same-id replaces" semantics refresh the brief
    with the latest prior-speaker list instead of stacking stale copies.
    """
    if not other_agent_names:
        return None

    if not prior_speaker_names:
        content = (
            f"You are participating in a round-table discussion with other "
            f"agents: {', '.join(other_agent_names)}. You are speaking FIRST "
            f"this turn. Give your perspective clearly and leave room for "
            f"others to add. Subsequent speakers will acknowledge or build on "
            f"your points. Their turns will later appear as user-role turns "
            f"prefixed with '[Name]: '. Address the human user, not the "
            f"other agents."
        )
    else:
        prior_list = ", ".join(prior_speaker_names)
        position = len(prior_speaker_names) + 1
        first_prior = prior_speaker_names[0]
        last_prior = prior_speaker_names[-1]
        content = (
            f"You are speaker #{position} in a round-table discussion. "
            f"Prior speakers, in order: {prior_list}. Their contributions "
            f"appear in the history as user-role turns prefixed with "
            f"'[Name]: '.\n\n"
            f"STRICT RULES for your response (these override any default "
            f"tendency to give a full standalone answer):\n"
            f"1. BEGIN by explicitly naming at least one prior speaker and "
            f"acknowledging, extending, or respectfully disagreeing with a "
            f"SPECIFIC point they made — e.g. \"Building on {first_prior}'s "
            f'point about X, ..." or "{last_prior} already covered Y, so '
            f"I'll focus on Z\".\n"
            f"2. DO NOT restate information a prior speaker has already "
            f"given. Skip any ground they have covered and add only what is "
            f"genuinely new or different from your perspective.\n"
            f"3. DO NOT parrot questions a prior speaker already asked the "
            f"user. Either answer the underlying intent yourself, or ask "
            f"something substantively different that hasn't been asked.\n"
            f"4. Address the human user (not the other agents). Stay in your "
            f"own voice, but KEEP YOUR CONTRIBUTION SHORTER than earlier "
            f"speakers' — much has already been said and brevity is valued."
        )

    return SystemMessage(
        id=f"rt-brief-{speaker_agent_id}",
        content=content,
    )


def _extract_ai_text(m: AIMessage) -> str:
    """Concatenate the text parts of an ``AIMessage``'s content.

    Handles plain-string content and the Anthropic list-of-blocks shape
    (``[{"type": "text", "text": "..."}, {"type": "tool_use", ...}]``).
    """
    content = m.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(str(block.get("text") or ""))
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    return str(content or "")
