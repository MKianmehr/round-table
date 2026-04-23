"""Part → SSE bytes. Pure encoder — no FastAPI, no LangGraph.

SSE framing is exactly `data: <json>\\n\\n`. Termination marker is
`data: [DONE]\\n\\n`. Heartbeat is the SSE comment `:ping\\n\\n` which is
ignored by EventSource / useChat but keeps proxies from idle-timing out.

Response headers are pinned per the v1 protocol:
    x-vercel-ai-ui-message-stream: v1
"""

from __future__ import annotations

from pydantic import BaseModel

_SSE_PREFIX = b"data: "
_SSE_SUFFIX = b"\n\n"
_DONE = b"data: [DONE]\n\n"
_HEARTBEAT = b":ping\n\n"


def encode_part(part: BaseModel) -> bytes:
    """Serialize a ``Part`` Pydantic model to a framed SSE event.

    ``model_dump_json(exclude_none=True)`` drops optional fields we didn't set
    so the wire output stays lean and matches ``ui-message-chunks.ts``.
    """
    return (
        _SSE_PREFIX
        + part.model_dump_json(exclude_none=True).encode("utf-8")
        + _SSE_SUFFIX
    )


def encode_done() -> bytes:
    return _DONE


def encode_heartbeat() -> bytes:
    return _HEARTBEAT


def sse_headers() -> dict[str, str]:
    """Response headers required by the Vercel AI SDK UI Message Stream v1.

    ``x-vercel-ai-ui-message-stream: v1`` is non-negotiable — useChat refuses
    streams without it.
    ``X-Accel-Buffering: no`` tells nginx not to buffer SSE.
    """
    return {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
        "x-vercel-ai-ui-message-stream": "v1",
    }
