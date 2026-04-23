"""Recall: one prefix ``asearch`` + Python-side visibility filter.

Avoids N sequential per-namespace searches that would otherwise be needed
to surface shared profile + this agent's own private memories.
"""

from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING

from src.core.config import get_settings
from src.memory.namespaces import is_visible_to_agent, namespace_kind, user_root

if TYPE_CHECKING:
    from langgraph.store.base import BaseStore

logger = logging.getLogger(__name__)


async def recall(
    store: BaseStore,
    user_id: uuid.UUID,
    agent_id: uuid.UUID,
    query: str,
    *,
    limit: int = 5,
    over_fetch: int = 20,
) -> list[str]:
    """Return up to ``limit`` formatted memory lines relevant to ``query``.

    One prefix search over ``("users", user_id)`` covers shared profile + every
    agent's private subtree for this user; we filter in Python by visibility
    rule. This avoids N sequential ``asearch`` calls per namespace.

    Hits without ``.score`` or below the configured threshold are dropped;
    over-fetching then trimming protects top-k recall when noisy hits land in
    the top slots.
    """
    settings = get_settings()
    threshold = settings.memory.RECALL_SCORE_THRESHOLD

    try:
        hits = await store.asearch(
            user_root(user_id),
            query=query,
            limit=over_fetch,
            refresh_ttl=True,
        )
    except Exception:
        logger.exception("Memory asearch failed; returning empty recall")
        return []

    visible: list[tuple[float, str, str]] = []  # (score, kind, text)
    for hit in hits:
        score = getattr(hit, "score", None)
        if score is None or score < threshold:
            continue
        if not is_visible_to_agent(hit.namespace, user_id, agent_id):
            continue
        kind = namespace_kind(hit.namespace) or "unknown"
        value = hit.value or {}
        text = value.get("text")
        if not text:
            continue
        visible.append((float(score), kind, str(text)))

    visible.sort(key=lambda row: row[0], reverse=True)
    trimmed = visible[:limit]
    return [f"[{kind}] {text}" for _, kind, text in trimmed]
