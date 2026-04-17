"""SSE streaming for the Round Table agent.

Implements the Vercel AI SDK Data Stream Protocol so the frontend can
consume events with @ai-sdk/react or @assistant-ui/react.

Protocol reference (event types):
  start → start-step → [text-start/text-delta/text-end]* → finish-step → finish → [DONE]

Custom data events use the "data-{type}" pattern:
  data-speaker-update  — announces which participant is speaking

Session strategy (from database.py):
  - Pre-stream DB work uses get_session() (explicit lifetime)
  - LLM streaming holds NO database connection
  - Post-stream saves use shielded_session() (cancel-safe)
"""

import json
import logging
import uuid
from collections.abc import AsyncGenerator
from dataclasses import dataclass

from langchain_core.messages import HumanMessage

from src.chat.checkpointer import get_checkpointer
from src.chat.repository import ChatMessageRepository
from src.chat.schemas import MessageRole
from src.core.database import shielded_session
from src.graphs.round_table.graph import compile_graph

logger = logging.getLogger(__name__)


# ── SSE Helpers (Vercel AI SDK format) ───────────────────────


def _sse(data: dict | str) -> str:
    """Format a single SSE event: data: {json}\n\n or data: [DONE]\n\n"""
    if isinstance(data, str):
        return f"data: {data}\n\n"
    return f"data: {json.dumps(data)}\n\n"


def _generate_id(prefix: str = "msg") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


# ── Collected Turn ───────────────────────────────────────────


@dataclass
class _CollectedTurn:
    """Accumulates a single speaker's text during streaming."""

    sender_name: str
    round_number: int
    text: str = ""


# ── Stream Generator ─────────────────────────────────────────


async def stream_round_table(
    thread_id: uuid.UUID,
    user_query: str,
    participants: list[str],
    topic: str,
) -> AsyncGenerator[str]:
    """Async generator that streams the Round Table discussion as SSE events.

    Uses the Vercel AI SDK Data Stream Protocol:
      - start/finish/[DONE] for message lifecycle
      - start-step/finish-step for LLM call boundaries
      - text-start/text-delta/text-end for incremental text
      - data-speaker-update for participant announcements
    """
    collected_turns: list[_CollectedTurn] = []
    current_turn: _CollectedTurn | None = None
    active_text_id: str | None = None

    # Track participant rotation locally (mirrors graph's get_next_speaker)
    participant_idx = -1
    round_number = 0

    # Compile graph with persistent checkpointer
    checkpointer = await get_checkpointer()
    graph = compile_graph(checkpointer=checkpointer)

    # LangGraph config: thread_id links this invocation to prior state
    config = {
        "configurable": {"thread_id": str(thread_id)},
        "recursion_limit": 50,
    }

    input_state = {
        "messages": [HumanMessage(content=user_query)],
        "current_speaker": "",
        "participants": participants,
        "topic": topic,
        "round_number": 0,
        "summary": "",
    }

    message_id = _generate_id("msg")

    try:
        # ── Message lifecycle start ──────────────────────────
        yield _sse({"type": "start", "messageId": message_id})
        yield _sse({"type": "start-step"})

        async for event in graph.astream_events(
            input_state, config=config, version="v2"
        ):
            kind = event.get("event", "")

            # ── Node starts ──────────────────────────────────
            if kind == "on_chain_start":
                node_name = event.get("name", "")

                if node_name == "moderator":
                    round_number += 1

                    # Close previous text block if open
                    if active_text_id:
                        yield _sse({"type": "text-end", "id": active_text_id})
                        active_text_id = None

                    # Emit step boundary between speakers
                    if collected_turns:
                        yield _sse({"type": "finish-step"})
                        yield _sse({"type": "start-step"})

                    current_turn = _CollectedTurn(
                        sender_name="Moderator",
                        round_number=round_number,
                    )
                    yield _sse(
                        {
                            "type": "data-speaker-update",
                            "data": {
                                "sender": "Moderator",
                                "round": round_number,
                                "role": "moderator",
                            },
                        }
                    )

                    active_text_id = _generate_id("text")
                    yield _sse({"type": "text-start", "id": active_text_id})

                elif node_name == "participant":
                    if active_text_id:
                        yield _sse({"type": "text-end", "id": active_text_id})
                        active_text_id = None

                    yield _sse({"type": "finish-step"})
                    yield _sse({"type": "start-step"})

                    participant_idx = (participant_idx + 1) % len(participants)
                    speaker = participants[participant_idx]
                    current_turn = _CollectedTurn(
                        sender_name=speaker,
                        round_number=round_number,
                    )
                    yield _sse(
                        {
                            "type": "data-speaker-update",
                            "data": {
                                "sender": speaker,
                                "round": round_number,
                                "role": "participant",
                            },
                        }
                    )

                    active_text_id = _generate_id("text")
                    yield _sse({"type": "text-start", "id": active_text_id})

                elif node_name == "summary":
                    if active_text_id:
                        yield _sse({"type": "text-end", "id": active_text_id})
                        active_text_id = None

                    yield _sse({"type": "finish-step"})
                    yield _sse({"type": "start-step"})

                    current_turn = _CollectedTurn(
                        sender_name="Summary",
                        round_number=round_number,
                    )
                    yield _sse(
                        {
                            "type": "data-speaker-update",
                            "data": {
                                "sender": "Summary",
                                "role": "summary",
                            },
                        }
                    )

                    active_text_id = _generate_id("text")
                    yield _sse({"type": "text-start", "id": active_text_id})

            # ── LLM token stream ─────────────────────────────
            elif kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    content = chunk.content
                    if isinstance(content, str) and current_turn and active_text_id:
                        current_turn.text += content
                        yield _sse(
                            {
                                "type": "text-delta",
                                "id": active_text_id,
                                "delta": content,
                            }
                        )

            # ── Node ends ────────────────────────────────────
            elif kind == "on_chain_end":
                node_name = event.get("name", "")

                if node_name in ("moderator", "participant", "summary"):
                    if current_turn and current_turn.text:
                        collected_turns.append(current_turn)
                    current_turn = None

        # ── Close final text block and message lifecycle ─────
        if active_text_id:
            yield _sse({"type": "text-end", "id": active_text_id})

        yield _sse({"type": "finish-step"})
        yield _sse({"type": "finish"})
        yield _sse("[DONE]")

    except Exception as e:
        logger.exception("Error streaming round table discussion")
        if active_text_id:
            yield _sse({"type": "text-end", "id": active_text_id})
        yield _sse({"type": "error", "errorText": str(e)})
        yield _sse({"type": "finish-step"})
        yield _sse({"type": "finish"})
        yield _sse("[DONE]")

    # Save collected messages to DB (cancel-safe)
    if collected_turns:
        try:
            async with shielded_session() as db:
                repo = ChatMessageRepository(db)
                for turn in collected_turns:
                    await repo.create_message(
                        thread_id=thread_id,
                        role=MessageRole.ASSISTANT,
                        content={
                            "text": turn.text,
                            "metadata": {
                                "round": turn.round_number,
                                "sender": turn.sender_name,
                            },
                        },
                        sender_name=turn.sender_name,
                    )
                await db.commit()
        except Exception:
            logger.exception(
                "Failed to persist assistant messages for thread %s", thread_id
            )
