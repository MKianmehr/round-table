"""Background fact extraction.

Called from ARQ after a chat completes. Walks ``ChatMessage`` rows for the
thread, uses a small LLM to extract durable facts, classifies them as shared
vs agent-private, and writes via the dedupe-on-write path.

Runs outside any live request; only fires when the Store was initialized
at startup (i.e., an OpenAI ``LLMCredential`` exists).

TODO: re-embed migration job — when the embedding model changes, re-embed
every row whose ``embed_model`` differs from the current setting.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import select

from src.chat.models import ChatMessage, MessageRole
from src.core.database import get_session
from src.llm.factory import build_summarizer_model
from src.llm.repository import LLMCredentialRepository
from src.memory.namespaces import agent_episodic, agent_prefs, shared_profile
from src.memory.schema import memory_value
from src.memory.writer import save_memory

logger = logging.getLogger(__name__)


class ExtractedFact(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    kind: Literal["shared", "episodic", "prefs"] = "episodic"
    category: str = Field(default="general", max_length=64)
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    agent_id: str | None = None  # for kind in {episodic,prefs}; shared ignores it


class ExtractionResult(BaseModel):
    facts: list[ExtractedFact] = Field(default_factory=list)


_SYSTEM_PROMPT = """You extract durable facts from a multi-agent chat transcript.

Classify each fact:
- ``shared``: stable user-level facts (name, role, preferences across agents).
- ``episodic``: "agent X learned Y from the user" — tie to a specific agent_id.
- ``prefs``: "for agent X, user wants Y" — tie to a specific agent_id.

Return strict JSON: {"facts": [{"text", "kind", "category", "confidence", "agent_id"}]}

Skip greetings, filler, repetition, anything said only once with low confidence.
Prefer 3-5 high-signal facts over 20 noisy ones.
"""


async def extract(thread_id: uuid.UUID, store: Any, *, max_messages: int = 500) -> int:
    """Extract facts from ``thread_id`` and write them to ``store``.

    Returns the number of facts saved. Never raises — ARQ retries the whole job.

    ``max_messages`` caps the transcript window to bound LLM input + memory
    use on long-lived threads. We take the most recent N (extraction targets
    new context).
    """
    async with get_session() as session:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(max_messages)
        )
        result = await session.execute(stmt)
        rows = list(reversed(result.scalars().all()))

        if not rows:
            return 0

        # Build a transcript line per message, tagged with sender + agent_id.
        transcript_lines: list[str] = []
        user_id: uuid.UUID | None = None
        for row in rows:
            user_id = user_id or row.user_id
            sender = row.sender_name or (
                "user" if row.role == MessageRole.USER else row.role.value
            )
            agent_tag = f" [agent={row.agent_id}]" if row.agent_id else ""
            text = (row.content or {}).get("text") or ""
            if text:
                transcript_lines.append(f"{sender}{agent_tag}: {text}")

        if user_id is None or not transcript_lines:
            return 0

        credential = await LLMCredentialRepository(session).get_memory_credential(
            user_id
        )

    if credential is None:
        logger.info(
            "extract: no LLMCredential for user %s; skipping thread %s",
            user_id,
            thread_id,
        )
        return 0

    llm = build_summarizer_model(credential).with_structured_output(ExtractionResult)
    try:
        parsed: ExtractionResult = await llm.ainvoke(  # type: ignore[assignment]
            [
                ("system", _SYSTEM_PROMPT),
                ("user", "\n".join(transcript_lines)),
            ]
        )
    except Exception:
        logger.exception("Fact extraction LLM call failed for thread %s", thread_id)
        return 0

    saved = 0
    for fact in parsed.facts:
        value = memory_value(
            fact.text,
            category=fact.category,
            source="extractor",
            thread_id=str(thread_id),
            confidence=fact.confidence,
        )
        if fact.kind == "shared":
            ns = shared_profile(user_id)
        else:
            if not fact.agent_id:
                continue
            try:
                aid = uuid.UUID(fact.agent_id)
            except ValueError:
                continue
            ns = (
                agent_episodic(user_id, aid)
                if fact.kind == "episodic"
                else agent_prefs(user_id, aid)
            )
        try:
            await save_memory(store, ns, value)
            saved += 1
        except Exception:
            logger.exception("Failed to save extracted fact (kind=%s)", fact.kind)

    return saved
