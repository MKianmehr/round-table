"""Provider chunk shape normalization."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.chat.streaming.blocks import StreamBlock, extract_blocks


@dataclass
class FakeChunk:
    """Stand-in for AIMessageChunk so tests don't need langchain_core installed."""

    content: Any = ""
    additional_kwargs: dict = field(default_factory=dict)


def test_plain_string_content():
    blocks = extract_blocks(FakeChunk(content="hello"))
    assert blocks == [StreamBlock("text", "hello")]


def test_empty_string_yields_nothing():
    assert extract_blocks(FakeChunk(content="")) == []


def test_anthropic_thinking_then_text():
    chunk = FakeChunk(
        content=[
            {"type": "thinking", "thinking": "deciding"},
            {"type": "text", "text": "hi"},
        ]
    )
    assert extract_blocks(chunk) == [
        StreamBlock("thinking", "deciding"),
        StreamBlock("text", "hi"),
    ]


def test_deepseek_reasoning_content():
    chunk = FakeChunk(
        content="answer", additional_kwargs={"reasoning_content": "step-by-step"}
    )
    assert extract_blocks(chunk) == [
        StreamBlock("text", "answer"),
        StreamBlock("thinking", "step-by-step"),
    ]


def test_mixed_anthropic_blocks_plus_reasoning_content():
    chunk = FakeChunk(
        content=[
            {"type": "thinking", "thinking": "first"},
            {"type": "text", "text": "result"},
        ],
        additional_kwargs={"reasoning_content": "extra"},
    )
    assert extract_blocks(chunk) == [
        StreamBlock("thinking", "first"),
        StreamBlock("text", "result"),
        StreamBlock("thinking", "extra"),
    ]


def test_text_delta_and_thinking_delta_aliases():
    """Some integrations use _delta suffixes for incremental shapes."""
    chunk = FakeChunk(
        content=[
            {"type": "thinking_delta", "delta": "tk"},
            {"type": "text_delta", "delta": "tx"},
        ]
    )
    assert extract_blocks(chunk) == [
        StreamBlock("thinking", "tk"),
        StreamBlock("text", "tx"),
    ]


def test_unknown_block_types_ignored():
    chunk = FakeChunk(
        content=[
            {"type": "tool_use", "name": "foo"},
            {"type": "text", "text": "ok"},
        ]
    )
    assert extract_blocks(chunk) == [StreamBlock("text", "ok")]


def test_no_content_no_kwargs():
    chunk = FakeChunk(content=None)
    assert extract_blocks(chunk) == []
