"""Normalize provider-specific ``AIMessageChunk`` content shapes into typed
``StreamBlock``s — Anthropic multi-block thinking/text, DeepSeek/o-series
``reasoning_content``, and plain-text strings — for the adapter to consume.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True, slots=True)
class StreamBlock:
    kind: Literal["text", "thinking"]
    delta: str


def extract_blocks(chunk: Any) -> list[StreamBlock]:
    """Return the ordered list of blocks in ``chunk`` (may be empty).

    Order matters: Anthropic emits thinking chunks before text chunks in the
    same delta stream, so we keep their natural order. ``reasoning_content``
    from OpenAI o-series / DeepSeek is appended as a thinking block.
    """
    blocks: list[StreamBlock] = []
    content = getattr(chunk, "content", None)

    if isinstance(content, str):
        if content:
            blocks.append(StreamBlock("text", content))
    elif isinstance(content, list):
        for item in content:
            if not isinstance(item, dict):
                continue
            item_type = item.get("type")
            if item_type == "text":
                text = item.get("text")
                if text:
                    blocks.append(StreamBlock("text", text))
            elif item_type == "thinking":
                thinking = item.get("thinking")
                if thinking:
                    blocks.append(StreamBlock("thinking", thinking))
            elif item_type == "text_delta":  # some integrations use this
                text = item.get("text") or item.get("delta")
                if text:
                    blocks.append(StreamBlock("text", text))
            elif item_type == "thinking_delta":
                thinking = item.get("thinking") or item.get("delta")
                if thinking:
                    blocks.append(StreamBlock("thinking", thinking))

    additional = getattr(chunk, "additional_kwargs", None)
    if isinstance(additional, dict):
        reasoning = additional.get("reasoning_content")
        if reasoning:
            blocks.append(StreamBlock("thinking", str(reasoning)))

    return blocks
