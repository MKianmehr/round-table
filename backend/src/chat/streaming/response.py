"""FastAPI ``StreamingResponse`` wrapper — the only FastAPI-aware module.

Emits heartbeats (`:ping\\n\\n`) on silence to keep proxies (nginx, Cloudflare,
Heroku router) from idle-timing out the connection. Closes the emitter and
surfaces any driver-task exception AFTER the `[DONE]` marker, so the stream
always ends cleanly on the client even when the backend fails.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from contextlib import suppress

from fastapi.responses import StreamingResponse

from src.chat.streaming.emitter import Emitter
from src.chat.streaming.encoder import (
    encode_done,
    encode_heartbeat,
    encode_part,
    sse_headers,
)


def make_streaming_response(
    emitter: Emitter,
    driver_task: asyncio.Task,
    *,
    heartbeat_seconds: float = 15.0,
) -> StreamingResponse:
    async def generator() -> AsyncIterator[bytes]:
        parts_iter = emitter.parts()
        last_emit = time.monotonic()
        try:
            while True:
                try:
                    part = await asyncio.wait_for(
                        parts_iter.__anext__(), timeout=heartbeat_seconds
                    )
                except TimeoutError:
                    now = time.monotonic()
                    if now - last_emit >= heartbeat_seconds:
                        yield encode_heartbeat()
                        last_emit = now
                    continue
                except StopAsyncIteration:
                    break

                yield encode_part(part)
                last_emit = time.monotonic()
        finally:
            yield encode_done()
            # Surface driver exceptions after the [DONE] marker so the client
            # still gets a clean stream terminator even on backend failure.
            with suppress(Exception):
                await driver_task
                # Already emitted as an ``error`` part by the driver. Swallow.

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers=sse_headers(),
    )
