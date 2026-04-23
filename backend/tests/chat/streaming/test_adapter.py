"""Adapter event-translation tests.

Feeds fake LangGraph stream events into ``drive`` and asserts the resulting
sequence of emitter method calls. Avoids importing langgraph or langchain_core
by stubbing the ``graph`` and using ``FakeChunk``s for messages mode.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

import pytest

from src.chat.streaming.adapter import drive
from src.chat.streaming.emitter import Emitter


@dataclass
class FakeChunk:
    content: Any = ""
    additional_kwargs: dict = field(default_factory=dict)
    tool_calls: list = field(default_factory=list)


class FakeGraph:
    def __init__(self, events: list):
        self._events = events

    def astream(self, *_args, **_kwargs) -> AsyncIterator:
        events = self._events

        async def _gen():
            for e in events:
                yield e

        return _gen()


# LangGraph 1.1 astream(version="v2") normalizes every event to this shape:
#     {"type": <mode>, "ns": <namespace_tuple>, "data": <payload>}
# These helpers keep test fixtures readable while matching the contract.


def _custom(payload: dict) -> dict:
    return {"type": "custom", "ns": (), "data": payload}


def _messages(chunk: Any, metadata: dict) -> dict:
    return {"type": "messages", "ns": (), "data": (chunk, metadata)}


@pytest.mark.asyncio
async def test_single_agent_step_text_only():
    aid = uuid.UUID("11111111-1111-1111-1111-111111111111")
    events = [
        _custom({"type": "agent_start", "agent_id": str(aid), "agent_name": "Bob"}),
        _messages(FakeChunk(content="hello "), {"tags": [f"agent:{aid}"]}),
        _messages(FakeChunk(content="world"), {"tags": [f"agent:{aid}"]}),
        _custom({"type": "agent_end", "agent_id": str(aid), "agent_name": "Bob"}),
    ]

    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = []
    async for p in emitter.parts():
        parts.append(p)
    turns = await drive_task

    types = [p.type for p in parts]
    assert types == [
        "start",
        "start-step",
        "data-agent-typing",
        "text-start",
        "text-delta",
        "text-delta",
        "text-end",
        "data-agent-done",
        "finish-step",
        "finish",
    ]
    assert len(turns) == 1
    assert turns[0].agent_id == aid
    assert turns[0].agent_name == "Bob"
    assert turns[0].text == "hello world"
    assert turns[0].thinking == ""


@pytest.mark.asyncio
async def test_thinking_then_text_lazy_reasoning_block():
    aid = uuid.UUID("22222222-2222-2222-2222-222222222222")
    events = [
        _custom({"type": "agent_start", "agent_id": str(aid), "agent_name": "A"}),
        _messages(
            FakeChunk(content=[{"type": "thinking", "thinking": "ponder"}]),
            {"tags": [f"agent:{aid}"]},
        ),
        _messages(
            FakeChunk(content=[{"type": "text", "text": "ok"}]),
            {"tags": [f"agent:{aid}"]},
        ),
        _custom({"type": "agent_end", "agent_id": str(aid), "agent_name": "A"}),
    ]

    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = [p async for p in emitter.parts()]
    turns = await drive_task

    types = [p.type for p in parts]
    # reasoning-start fires lazily on first thinking delta;
    # reasoning-end fires before the first text-delta.
    assert "reasoning-start" in types
    assert "reasoning-end" in types
    rs = types.index("reasoning-start")
    re = types.index("reasoning-end")
    td = types.index("text-delta")
    assert rs < re < td
    assert turns[0].text == "ok"
    assert turns[0].thinking == "ponder"


@pytest.mark.asyncio
async def test_nostream_tag_filters_summarizer_tokens():
    aid = uuid.UUID("33333333-3333-3333-3333-333333333333")
    events = [
        _custom({"type": "agent_start", "agent_id": str(aid), "agent_name": "A"}),
        _messages(FakeChunk(content="ignore"), {"tags": ["nostream"]}),
        _messages(FakeChunk(content="keep"), {"tags": [f"agent:{aid}"]}),
        _custom({"type": "agent_end", "agent_id": str(aid), "agent_name": "A"}),
    ]

    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = [p async for p in emitter.parts()]
    turns = await drive_task
    deltas = [p.delta for p in parts if p.type == "text-delta"]
    assert deltas == ["keep"]
    assert turns[0].text == "keep"


@pytest.mark.asyncio
async def test_two_agents_two_steps():
    a1 = uuid.UUID("44444444-4444-4444-4444-444444444444")
    a2 = uuid.UUID("55555555-5555-5555-5555-555555555555")
    events = [
        _custom({"type": "agent_start", "agent_id": str(a1), "agent_name": "A1"}),
        _messages(FakeChunk(content="one"), {"tags": [f"agent:{a1}"]}),
        _custom({"type": "agent_end", "agent_id": str(a1), "agent_name": "A1"}),
        _custom({"type": "agent_start", "agent_id": str(a2), "agent_name": "A2"}),
        _messages(FakeChunk(content="two"), {"tags": [f"agent:{a2}"]}),
        _custom({"type": "agent_end", "agent_id": str(a2), "agent_name": "A2"}),
    ]
    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = [p async for p in emitter.parts()]
    turns = await drive_task
    step_starts = [p.type for p in parts].count("start-step")
    step_ends = [p.type for p in parts].count("finish-step")
    assert step_starts == 2
    assert step_ends == 2
    assert [t.agent_id for t in turns] == [a1, a2]


@dataclass
class FakeToolMessage:
    tool_call_id: str
    content: Any = ""
    type: str = "tool"


@pytest.mark.asyncio
async def test_tool_call_and_result_surface_as_protocol_parts():
    aid = uuid.UUID("77777777-7777-7777-7777-777777777777")
    call_chunk = FakeChunk()
    call_chunk.tool_calls = [
        {"id": "call_abc", "name": "save_shared_user_fact", "args": {"text": "hi"}}
    ]
    result = FakeToolMessage(tool_call_id="call_abc", content="saved shared fact (ab)")

    events = [
        _custom({"type": "agent_start", "agent_id": str(aid), "agent_name": "T"}),
        _messages(call_chunk, {"tags": [f"agent:{aid}"]}),
        _messages(result, {"tags": [f"agent:{aid}"]}),
        _messages(FakeChunk(content="done"), {"tags": [f"agent:{aid}"]}),
        _custom({"type": "agent_end", "agent_id": str(aid), "agent_name": "T"}),
    ]

    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = [p async for p in emitter.parts()]
    await drive_task

    # Tool call surfaces both as start + available.
    tool_starts = [p for p in parts if p.type == "tool-input-start"]
    tool_avail = [p for p in parts if p.type == "tool-input-available"]
    tool_out = [p for p in parts if p.type == "tool-output-available"]
    assert len(tool_starts) == 1 and tool_starts[0].toolCallId == "call_abc"
    assert len(tool_avail) == 1 and tool_avail[0].input == {"text": "hi"}
    assert len(tool_out) == 1 and tool_out[0].output == "saved shared fact (ab)"


@pytest.mark.asyncio
async def test_tool_call_not_re_emitted_on_subsequent_chunks():
    aid = uuid.UUID("88888888-8888-8888-8888-888888888888")
    call_chunk_1 = FakeChunk()
    call_chunk_1.tool_calls = [
        {"id": "call_x", "name": "recall", "args": {"query": "q"}}
    ]
    call_chunk_2 = FakeChunk()
    call_chunk_2.tool_calls = [
        {"id": "call_x", "name": "recall", "args": {"query": "q"}}
    ]

    events = [
        _custom({"type": "agent_start", "agent_id": str(aid), "agent_name": "T"}),
        _messages(call_chunk_1, {"tags": [f"agent:{aid}"]}),
        _messages(call_chunk_2, {"tags": [f"agent:{aid}"]}),
        _custom({"type": "agent_end", "agent_id": str(aid), "agent_name": "T"}),
    ]

    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = [p async for p in emitter.parts()]
    await drive_task

    starts = [p for p in parts if p.type == "tool-input-start"]
    assert len(starts) == 1


@pytest.mark.asyncio
async def test_memory_recall_event_emits_data_memory():
    aid = uuid.UUID("66666666-6666-6666-6666-666666666666")
    events = [
        _custom({"type": "agent_start", "agent_id": str(aid), "agent_name": "M"}),
        _custom(
            {
                "type": "memory_recall",
                "agent_id": str(aid),
                "kind": "recall",
                "count": 3,
            }
        ),
        _messages(FakeChunk(content="done"), {"tags": [f"agent:{aid}"]}),
        _custom({"type": "agent_end", "agent_id": str(aid), "agent_name": "M"}),
    ]
    emitter = Emitter()
    drive_task = asyncio.create_task(
        drive(FakeGraph(events), {}, {}, emitter, request=None)
    )
    parts = [p async for p in emitter.parts()]
    await drive_task
    memories = [p for p in parts if p.type == "data-memory"]
    assert len(memories) == 1
    assert memories[0].data["count"] == 3
    assert memories[0].transient is True
