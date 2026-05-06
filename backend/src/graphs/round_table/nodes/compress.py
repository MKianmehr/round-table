from __future__ import annotations

from langchain_core.messages import BaseMessage, RemoveMessage, SystemMessage
from langgraph.runtime import Runtime
from langgraph.types import Command

from src.core.config import get_settings
from src.graphs.round_table.prompts import COMPRESS_PREFIX, COMPRESS_SYSTEM
from src.graphs.round_table.state import RTContext, RTState


async def compress(state: RTState, runtime: Runtime[RTContext]) -> Command:
    """Bound the shared transcript to keep it under the model's context window.

    ``RTState.messages`` uses ``add_messages`` as the reducer, which APPENDS
    (deduping by id). To actually shrink the transcript we emit a
    ``RemoveMessage(id=...)`` for every head entry — the reducer pops the
    matching ids out on merge.

    Head removal happens unconditionally once the threshold is exceeded —
    otherwise a user without a memory credential eventually OOMs the
    model's context. When a summarizer IS available, we also append a
    summary ``SystemMessage`` so no information is lost; without one we
    simply truncate.
    """
    cfg = get_settings().orchestrator
    messages = list(state.get("messages") or [])
    if len(messages) <= cfg.COMPRESS_THRESHOLD:
        return Command(goto="speak")

    keep_last = cfg.KEEP_LAST
    split_idx = len(messages) - keep_last
    if split_idx < 0:
        split_idx = 0

    while (
        split_idx > 0
        and split_idx < len(messages)
        and getattr(messages[split_idx], "type", "") == "tool"
    ):
        split_idx -= 1

    head = messages[:split_idx]

    updates: list[BaseMessage] = []
    summarizer = runtime.context["summarizer"]

    if summarizer is not None and head:
        transcript = "\n".join(_format_message(m) for m in head)
        summary_msg = await summarizer.ainvoke(
            [("system", COMPRESS_SYSTEM), ("user", transcript)]
        )
        summary_text = str(getattr(summary_msg, "content", summary_msg))

        # Remove all head messages except the last one
        for m in head[:-1]:
            mid = getattr(m, "id", None)
            if mid:
                updates.append(RemoveMessage(id=mid))

        # Replace the last head message with the summary so it stays before the tail
        last_head_msg = head[-1]
        last_head_id = getattr(last_head_msg, "id", None)
        if last_head_id:
            updates.append(
                SystemMessage(
                    id=last_head_id, content=f"{COMPRESS_PREFIX}{summary_text}"
                )
            )
        else:
            updates.append(SystemMessage(content=f"{COMPRESS_PREFIX}{summary_text}"))
    else:
        # Without a summarizer, just drop the head
        for m in head:
            mid = getattr(m, "id", None)
            if mid:
                updates.append(RemoveMessage(id=mid))

    return Command(goto="speak", update={"messages": updates})


def _format_message(m: BaseMessage) -> str:
    name = getattr(m, "name", None) or getattr(m, "type", "") or "msg"
    return f"{name}: {getattr(m, 'content', '')}"
