"""Dedupe-on-write: semantic search before insert, update in-place on hit."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.core.config import get_settings
from src.memory.schema import MemoryValue

if TYPE_CHECKING:
    from langgraph.store.base import BaseStore

logger = logging.getLogger(__name__)


async def save_memory(
    store: BaseStore,
    namespace: tuple[str, ...],
    value: MemoryValue,
) -> str:
    """Write ``value`` to ``namespace``, deduping against near-identical existing entries.

    If a semantic search in the same namespace returns a hit with
    ``score >= MEMORY_DEDUPE_SCORE_THRESHOLD``, the existing row is updated
    in place (keeping its key) and we keep the newer ``created_at``.

    Returns the key used.
    """
    settings = get_settings()
    dedupe = settings.memory.DEDUPE_SCORE_THRESHOLD

    try:
        hits = await store.asearch(namespace, query=value.text, limit=1)
    except Exception:
        logger.exception("Dedupe asearch failed; falling through to fresh insert")
        hits = []

    payload = value.model_dump(mode="json")
    payload["embed_model"] = (
        payload.get("embed_model") or settings.embeddings.EMBEDDING_MODEL
    )
    payload["created_at"] = payload.get("created_at") or datetime.now(UTC).isoformat()

    if hits:
        top = hits[0]
        score = getattr(top, "score", None)
        if score is not None and score >= dedupe:
            await store.aput(namespace, key=top.key, value=payload)
            return top.key

    key = uuid.uuid4().hex
    await store.aput(namespace, key=key, value=payload)
    return key
