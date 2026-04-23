"""Queue-backed ergonomic API for emitting protocol parts.

The driver (adapter.drive) writes high-level method calls here; the response
layer reads the queue and encodes to bytes. The queue is bounded (``maxsize``)
to apply backpressure on the graph if the wire can't keep up.

No FastAPI imports. No LangGraph imports. Pure protocol + asyncio.
"""

from __future__ import annotations

import asyncio
import uuid as _uuid
from collections.abc import AsyncIterator
from typing import Any

from src.chat.streaming.protocol import (
    DataPart,
    ErrorPart,
    FinishPart,
    FinishStepPart,
    Part,
    ReasoningDeltaPart,
    ReasoningEndPart,
    ReasoningStartPart,
    StartPart,
    StartStepPart,
    TextDeltaPart,
    TextEndPart,
    TextStartPart,
    ToolInputAvailablePart,
    ToolInputStartPart,
    ToolOutputAvailablePart,
)

_SENTINEL: object = object()


class Emitter:
    def __init__(self, *, maxsize: int = 512) -> None:
        self._q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._closed = False

    # ── Lifecycle ─────────────────────────────────────────────

    async def start(self, message_id: str | None = None) -> None:
        await self._put(StartPart(messageId=message_id))

    async def start_step(self) -> None:
        await self._put(StartStepPart())

    async def finish_step(self) -> None:
        await self._put(FinishStepPart())

    async def finish(
        self,
        *,
        reason: str | None = None,
    ) -> None:
        # "stop" is the Vercel finishReason for clean end-of-turn.
        await self._put(FinishPart(finishReason=reason or "stop"))

    async def error(self, text: str) -> None:
        await self._put(ErrorPart(errorText=text))

    # ── Text ──────────────────────────────────────────────────

    async def text_start(self, block_id: str) -> None:
        await self._put(TextStartPart(id=block_id))

    async def text_delta(self, block_id: str, delta: str) -> None:
        if not delta:
            return
        await self._put(TextDeltaPart(id=block_id, delta=delta))

    async def text_end(self, block_id: str) -> None:
        await self._put(TextEndPart(id=block_id))

    # ── Reasoning ─────────────────────────────────────────────

    async def reasoning_start(self, block_id: str) -> None:
        await self._put(ReasoningStartPart(id=block_id))

    async def reasoning_delta(self, block_id: str, delta: str) -> None:
        if not delta:
            return
        await self._put(ReasoningDeltaPart(id=block_id, delta=delta))

    async def reasoning_end(self, block_id: str) -> None:
        await self._put(ReasoningEndPart(id=block_id))

    # ── Tools ────────────────────────────────────────────────

    async def tool_input_start(self, tool_call_id: str, tool_name: str) -> None:
        await self._put(ToolInputStartPart(toolCallId=tool_call_id, toolName=tool_name))

    async def tool_input_available(
        self,
        tool_call_id: str,
        tool_name: str,
        input: Any,  # noqa: A002 — Vercel spec
    ) -> None:
        await self._put(
            ToolInputAvailablePart(
                toolCallId=tool_call_id, toolName=tool_name, input=input
            )
        )

    async def tool_output_available(self, tool_call_id: str, output: Any) -> None:
        await self._put(ToolOutputAvailablePart(toolCallId=tool_call_id, output=output))

    # ── Transient data parts ──────────────────────────────────

    async def agent_typing(
        self, block_id: str, agent_id: _uuid.UUID, agent_name: str
    ) -> None:
        """Transient: display an "agent is typing" indicator. The ``id`` ties
        it to the upcoming text block so the UI can swap the chip on first
        ``text-delta``.
        """
        await self._put(
            DataPart(
                type="data-agent-typing",
                id=block_id,
                data={"agent_id": str(agent_id), "agent_name": agent_name},
                transient=True,
            )
        )

    async def agent_done(self, agent_id: _uuid.UUID, agent_name: str) -> None:
        await self._put(
            DataPart(
                type="data-agent-done",
                data={"agent_id": str(agent_id), "agent_name": agent_name},
                transient=True,
            )
        )

    async def data_memory(self, *, kind: str, agent_id: _uuid.UUID, count: int) -> None:
        await self._put(
            DataPart(
                type="data-memory",
                data={"kind": kind, "agent_id": str(agent_id), "count": count},
                transient=True,
            )
        )

    async def data_custom(
        self,
        name: str,
        payload: dict,
        *,
        id: str | None = None,  # noqa: A002 — matches Vercel spec field name
        transient: bool | None = None,
    ) -> None:
        await self._put(
            DataPart(type=f"data-{name}", data=payload, id=id, transient=transient)
        )

    # ── Iteration + close ────────────────────────────────────

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        await self._q.put(_SENTINEL)

    async def parts(self) -> AsyncIterator[Part]:
        while True:
            item = await self._q.get()
            if item is _SENTINEL:
                break
            yield item

    # ── Private ──────────────────────────────────────────────

    async def _put(self, part: Part) -> None:
        if self._closed:
            return
        await self._q.put(part)
