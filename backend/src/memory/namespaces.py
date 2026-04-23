"""Hybrid namespace scheme:

    ("users", user_id, "profile")                        — shared across agents
    ("users", user_id, "agent", agent_id, "episodic")    — private per agent
    ("users", user_id, "agent", agent_id, "prefs")       — private per agent

All ids are stringified UUIDs. Prefix searches on ``("users", user_id)``
retrieve every memory visible to any of that user's agents, which we then
filter in Python by visibility rule (see :mod:`src.memory.reader`).
"""

from __future__ import annotations

import uuid
from typing import Literal

Kind = Literal["profile", "episodic", "prefs"]


def user_root(user_id: uuid.UUID) -> tuple[str, str]:
    return ("users", str(user_id))


def shared_profile(user_id: uuid.UUID) -> tuple[str, str, str]:
    return ("users", str(user_id), "profile")


def agent_episodic(
    user_id: uuid.UUID, agent_id: uuid.UUID
) -> tuple[str, str, str, str, str]:
    return ("users", str(user_id), "agent", str(agent_id), "episodic")


def agent_prefs(
    user_id: uuid.UUID, agent_id: uuid.UUID
) -> tuple[str, str, str, str, str]:
    return ("users", str(user_id), "agent", str(agent_id), "prefs")


def is_visible_to_agent(
    ns: tuple[str, ...], user_id: uuid.UUID, agent_id: uuid.UUID
) -> bool:
    """Return True iff namespace ``ns`` is readable by agent ``agent_id``.

    Shared profile is always visible. Other-agent private namespaces never are.
    Own private namespaces (both episodic + prefs) are visible.
    """
    uid = str(user_id)
    aid = str(agent_id)
    if len(ns) < 2 or ns[0] != "users" or ns[1] != uid:
        return False
    if len(ns) == 3 and ns[2] == "profile":
        return True
    return bool(len(ns) >= 5 and ns[2] == "agent" and ns[3] == aid)


def namespace_kind(ns: tuple[str, ...]) -> Kind | None:
    """Extract the human-readable kind for display."""
    if len(ns) == 3 and ns[2] == "profile":
        return "profile"
    if len(ns) >= 5 and ns[2] == "agent":
        kind = ns[4]
        if kind in ("episodic", "prefs"):
            return kind  # type: ignore[return-value]
    return None
