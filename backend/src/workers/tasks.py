"""ARQ tasks.

Functions take ``ctx: dict`` as the first arg per ARQ contract; the
``"resources"`` key holds the ``Resources`` instance built in
``WorkerSettings.on_startup``.

All jobs are designed to be idempotent — ARQ is at-least-once.
"""

from __future__ import annotations

import logging
import uuid

from src.memory.extractor import extract

logger = logging.getLogger(__name__)


async def extract_memories(ctx: dict, thread_id: str) -> dict:
    """Background memory extraction for a freshly-completed chat.

    Deferred ~5s by the chat router so transient writes settle before we
    walk the rows.
    """
    resources = ctx["resources"]
    if resources.store is None:
        return {"saved": 0, "skipped": "memory_disabled"}
    try:
        tid = uuid.UUID(thread_id)
    except ValueError:
        logger.warning("extract_memories: bad thread_id %r", thread_id)
        return {"saved": 0, "error": "bad_thread_id"}

    saved = await extract(tid, resources.store)
    logger.info("extract_memories: saved=%d for thread %s", saved, tid)
    return {"saved": saved}


async def consolidate_memories_nightly(ctx: dict) -> dict:
    """Nightly cron: walk active users' subtrees and merge near-duplicates.

    Real "active user" dispatch is out of scope (placeholder pagination).
    The dedupe-on-write path means this is also idempotent.
    """
    resources = ctx["resources"]
    if resources.store is None:
        return {"visited_namespaces": 0, "skipped": "memory_disabled"}
    visited = 0
    try:
        # Walk top-level user namespaces. ``alist_namespaces`` returns tuples
        # like ``("users", "<uid>", ...)``. ``max_depth=2`` keeps it cheap.
        cursor = 0
        page_size = 200
        while True:
            namespaces = await resources.store.alist_namespaces(
                prefix=("users",),
                max_depth=2,
                limit=page_size,
                offset=cursor,
            )
            if not namespaces:
                break
            visited += len(namespaces)
            cursor += page_size
            # TODO: per-namespace dedup pass (re-search top-K, merge >= 0.95).
    except Exception:
        logger.exception("consolidate_memories_nightly failed")
    return {"visited_namespaces": visited}


async def send_email(ctx: dict, to: str, subject: str, body: str) -> dict:
    """Placeholder — replace with real SMTP/SendGrid/SES integration."""
    logger.info("send_email to=%s subject=%s body_len=%d", to, subject, len(body))
    return {"status": "sent", "to": to, "subject": subject}
