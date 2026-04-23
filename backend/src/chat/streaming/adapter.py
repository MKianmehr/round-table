"""LangGraph → ``Emitter`` translator.

This is the ONLY module that imports BOTH LangGraph and the Vercel AI SDK
protocol. Everything below this line understands per-step state, chunk
shapes, and the lazy-reasoning-block rule. Everything above this line is
abstract — the orchestrator emits domain events via ``get_stream_writer``
like ``{"type": "agent_start", ...}``, NEVER protocol parts.

Per-step invariants:
  - A step = one agent's turn. Opened on ``agent_start`` custom event,
    closed on ``agent_end`` custom event.
  - Exactly one text block per step, id generated fresh on ``agent_start``.
  - At most one reasoning block per step; opened lazily on the first
    thinking delta, closed on the first text delta OR on ``agent_end``.
  - LLM tokens tagged ``nostream`` (summarizer, compress node) are dropped.
  - Tool calls surface as ``tool-input-start`` + ``tool-input-available``
    on the AIMessageChunk that finalizes them, and ``tool-output-available``
    when the matching ``ToolMessage`` arrives. ``recall`` also emits a
    transient ``data-memory`` part from within the tool (see
    ``src/memory/tools.py``) so AI Elements can render a chip.

Disconnect handling: a side-task polls ``request.is_disconnected()`` and
cancels the driver cleanly if the client drops. Any in-flight text block
is closed before ``finish`` fires.
"""

from __future__ import annotations

import asyncio
import logging
import uuid as _uuid
from contextlib import suppress
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from src.chat.streaming.blocks import extract_blocks
from src.chat.streaming.emitter import Emitter

if TYPE_CHECKING:
    from fastapi import Request
    from langgraph.graph.state import CompiledStateGraph

logger = logging.getLogger(__name__)

_NOSTREAM_TAG = "nostream"


@dataclass
class AccumulatedTurn:
    """Per-speaker accumulator the router reads in its ``finally`` to persist
    assistant rows after the stream completes.
    """

    agent_id: _uuid.UUID
    agent_name: str
    text: str = ""
    thinking: str = ""


@dataclass
class _StepState:
    agent_id: _uuid.UUID
    agent_name: str
    text_id: str
    text_open: bool = False
    reasoning_id: str | None = None
    emitted_tool_call_ids: set[str] = field(default_factory=set)
    accumulator: AccumulatedTurn = field(init=False)

    def __post_init__(self) -> None:
        self.accumulator = AccumulatedTurn(
            agent_id=self.agent_id, agent_name=self.agent_name
        )


@dataclass
class _DriverState:
    """Mutable state shared across event handlers for one ``drive`` invocation."""

    step: _StepState | None = None
    turns: list[AccumulatedTurn] = field(default_factory=list)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{_uuid.uuid4().hex[:16]}"


def _tags_from(metadata: Any) -> set[str]:
    """Extract the effective tag set from a ``messages`` event metadata dict."""
    if not isinstance(metadata, dict):
        return set()
    tags = metadata.get("tags") or []
    if isinstance(tags, list | tuple):
        return {str(t) for t in tags}
    return set()


async def drive(
    orchestrator: CompiledStateGraph,
    input_: dict,
    config: dict,
    emitter: Emitter,
    *,
    context: Any = None,
    request: Request | None = None,
    disconnect_poll_seconds: float = 1.0,
) -> list[AccumulatedTurn]:
    """Drive ``graph.astream`` and translate events to emitter calls.

    ``context`` matches the graph's ``context_schema`` — non-serializable
    runtime objects (agent runtimes, summarizer LLM) live here so they
    never touch the checkpointer.

    Returns the per-speaker accumulators so the caller can persist rows to
    ``chat_messages`` in its ``finally``.
    """
    state = _DriverState()

    message_id = _new_id("msg")
    await emitter.start(message_id=message_id)

    disconnect_task: asyncio.Task[None] | None = None
    if request is not None:
        disconnect_task = asyncio.create_task(
            _watch_disconnect(request, disconnect_poll_seconds)
        )

    try:
        astream = orchestrator.astream(
            input_,
            config,
            context=context,
            stream_mode=["messages", "custom"],
            subgraphs=True,
            version="v2",
        )
        async for event in astream:
            await _dispatch_event(event, emitter, state)

        # End of graph — close any open step defensively.
        if state.step is not None:
            await _close_step(state.step, emitter, abort=False)
            state.turns.append(state.step.accumulator)
            state.step = None

        await emitter.finish()
    except asyncio.CancelledError:
        logger.info("Driver cancelled mid-stream")
        if state.step is not None:
            await _close_step(state.step, emitter, abort=True)
            state.turns.append(state.step.accumulator)
        await emitter.finish(reason="other")
        raise
    except Exception as exc:
        logger.exception("Driver failed")
        if state.step is not None:
            await _close_step(state.step, emitter, abort=True)
            state.turns.append(state.step.accumulator)
        await emitter.error(str(exc))
        await emitter.finish(reason="error")
    finally:
        if disconnect_task is not None:
            disconnect_task.cancel()
            with suppress(asyncio.CancelledError, Exception):
                await disconnect_task
        await emitter.close()

    return state.turns


async def _watch_disconnect(request: Request, interval: float) -> None:
    while True:
        try:
            disconnected = await request.is_disconnected()
        except Exception:
            disconnected = False
        if disconnected:
            logger.info("Client disconnected; cancelling driver")
            raise asyncio.CancelledError()
        await asyncio.sleep(interval)


# ── Event dispatch ──────────────────────────────────────────────


async def _dispatch_event(event: Any, emitter: Emitter, state: _DriverState) -> None:
    """Translate one raw LangGraph event to emitter calls.

    ``astream(version="v2")`` normalizes every chunk to
    ``{"type": <mode>, "ns": <namespace_tuple>, "data": <payload>}``
    regardless of ``stream_mode`` or ``subgraphs``.
    """
    if not isinstance(event, dict):
        return
    mode = event.get("type")
    payload = event.get("data")
    if mode == "custom":
        await _handle_custom(payload, emitter, state)
    elif mode == "messages":
        await _handle_messages(payload, emitter, state)


async def _handle_custom(payload: Any, emitter: Emitter, state: _DriverState) -> None:
    if not isinstance(payload, dict):
        return
    kind = payload.get("type")

    if kind == "agent_start":
        # Close any leftover step defensively (shouldn't happen, but safe).
        if state.step is not None:
            await _close_step(state.step, emitter, abort=False)
            state.turns.append(state.step.accumulator)
            state.step = None

        try:
            agent_id = _uuid.UUID(str(payload["agent_id"]))
        except (KeyError, ValueError):
            logger.warning("agent_start missing/bad agent_id: %r", payload)
            return
        agent_name = str(payload.get("agent_name") or "")
        text_id = _new_id("txt")
        step = _StepState(agent_id=agent_id, agent_name=agent_name, text_id=text_id)
        state.step = step

        await emitter.start_step()
        await emitter.agent_typing(text_id, agent_id, agent_name)
        await emitter.text_start(text_id)
        step.text_open = True

    elif kind == "agent_end":
        if state.step is not None:
            await _close_step(state.step, emitter, abort=False)
            state.turns.append(state.step.accumulator)
            state.step = None

    elif kind == "memory_recall":
        agent_id_str = str(payload.get("agent_id") or "")
        try:
            agent_id = _uuid.UUID(agent_id_str)
        except ValueError:
            return
        await emitter.data_memory(
            kind=str(payload.get("kind") or "recall"),
            agent_id=agent_id,
            count=int(payload.get("count") or 0),
        )


async def _handle_messages(payload: Any, emitter: Emitter, state: _DriverState) -> None:
    step = state.step
    if step is None:
        return

    # ``messages`` mode yields ``(AIMessageChunk | ToolMessage, metadata: dict)``.
    if not isinstance(payload, tuple) or len(payload) != 2:
        return
    chunk, metadata = payload

    # Filter out summarizer / nostream tokens.
    if _NOSTREAM_TAG in _tags_from(metadata):
        return

    # Tool result — emitted by the ToolNode after a tool call completes.
    if _is_tool_message(chunk):
        tool_call_id = getattr(chunk, "tool_call_id", None)
        if tool_call_id:
            await emitter.tool_output_available(
                tool_call_id=str(tool_call_id),
                output=getattr(chunk, "content", None),
            )
        return

    # Tool calls on an AIMessageChunk. ``tool_calls`` holds the parsed
    # (id, name, args) once args JSON is complete; earlier partial chunks
    # (``tool_call_chunks``) are skipped — emitting once per finalized call
    # is enough for AI Elements to render a Tool.
    for call in getattr(chunk, "tool_calls", None) or ():
        call_id = _coerce_tool_call_id(call)
        if not call_id or call_id in step.emitted_tool_call_ids:
            continue
        step.emitted_tool_call_ids.add(call_id)
        tool_name = str(_coerce_tool_field(call, "name") or "")
        tool_input = _coerce_tool_field(call, "args") or {}
        await emitter.tool_input_start(call_id, tool_name)
        await emitter.tool_input_available(call_id, tool_name, tool_input)

    for block in extract_blocks(chunk):
        if block.kind == "thinking":
            if step.reasoning_id is None:
                step.reasoning_id = _new_id("rsn")
                await emitter.reasoning_start(step.reasoning_id)
            await emitter.reasoning_delta(step.reasoning_id, block.delta)
            step.accumulator.thinking += block.delta
        else:  # "text"
            if step.reasoning_id is not None:
                await emitter.reasoning_end(step.reasoning_id)
                step.reasoning_id = None
            if not step.text_open:
                await emitter.text_start(step.text_id)
                step.text_open = True
            await emitter.text_delta(step.text_id, block.delta)
            step.accumulator.text += block.delta


def _is_tool_message(chunk: Any) -> bool:
    """Duck-type a ``ToolMessage`` without importing langchain at module top."""
    return type(chunk).__name__ in ("ToolMessage", "ToolMessageChunk") or (
        hasattr(chunk, "tool_call_id") and getattr(chunk, "type", "") == "tool"
    )


def _coerce_tool_field(call: Any, field_name: str) -> Any:
    """Handle both dict-shaped tool calls and dataclass/Pydantic ones."""
    if isinstance(call, dict):
        return call.get(field_name)
    return getattr(call, field_name, None)


def _coerce_tool_call_id(call: Any) -> str | None:
    cid = _coerce_tool_field(call, "id")
    return str(cid) if cid else None


async def _close_step(step: _StepState, emitter: Emitter, *, abort: bool) -> None:
    if step.reasoning_id is not None:
        await emitter.reasoning_end(step.reasoning_id)
        step.reasoning_id = None
    if step.text_open:
        await emitter.text_end(step.text_id)
        step.text_open = False
    if not abort:
        await emitter.agent_done(step.agent_id, step.agent_name)
    await emitter.finish_step()
