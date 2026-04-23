"""Recall: visibility filter + score threshold + over-fetch trimming."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import pytest

from src.memory.reader import recall


@dataclass
class FakeHit:
    namespace: tuple
    value: dict
    score: float | None
    key: str = "k"


class FakeStore:
    def __init__(self, hits: list[FakeHit]):
        self._hits = hits

    async def asearch(self, namespace_prefix, *, query, limit=10, refresh_ttl=False):
        return self._hits


U = uuid.UUID("11111111-1111-1111-1111-111111111111")
A1 = uuid.UUID("22222222-2222-2222-2222-222222222222")
A2 = uuid.UUID("33333333-3333-3333-3333-333333333333")


def _profile_hit(text: str, score: float | None = 0.7) -> FakeHit:
    return FakeHit(
        namespace=("users", str(U), "profile"),
        value={"text": text},
        score=score,
    )


def _own_hit(text: str, score: float | None = 0.7) -> FakeHit:
    return FakeHit(
        namespace=("users", str(U), "agent", str(A1), "episodic"),
        value={"text": text},
        score=score,
    )


def _other_hit(text: str, score: float | None = 0.99) -> FakeHit:
    return FakeHit(
        namespace=("users", str(U), "agent", str(A2), "prefs"),
        value={"text": text},
        score=score,
    )


@pytest.mark.asyncio
async def test_other_agent_private_namespace_filtered_out():
    store = FakeStore([_other_hit("secret of agent 2"), _profile_hit("user is alice")])
    out = await recall(store, U, A1, "tell me")
    assert any("user is alice" in line for line in out)
    assert not any("secret of agent 2" in line for line in out)


@pytest.mark.asyncio
async def test_low_score_hits_dropped():
    store = FakeStore(
        [_profile_hit("noise", score=0.1), _profile_hit("signal", score=0.6)]
    )
    out = await recall(store, U, A1, "x")
    assert out == ["[profile] signal"]


@pytest.mark.asyncio
async def test_missing_score_dropped():
    store = FakeStore(
        [_profile_hit("no-score", score=None), _profile_hit("yes", score=0.5)]
    )
    out = await recall(store, U, A1, "x")
    assert out == ["[profile] yes"]


@pytest.mark.asyncio
async def test_format_lines_carry_kind_prefix():
    store = FakeStore(
        [_profile_hit("name=alice", score=0.9), _own_hit("loves cats", score=0.8)]
    )
    out = await recall(store, U, A1, "x")
    assert out[0] == "[profile] name=alice"
    assert out[1] == "[episodic] loves cats"


@pytest.mark.asyncio
async def test_limit_trims_after_filter():
    hits = [_profile_hit(f"fact {i}", score=0.9 - i * 0.01) for i in range(10)]
    store = FakeStore(hits)
    out = await recall(store, U, A1, "x", limit=3)
    assert len(out) == 3
    # Highest-score first.
    assert out[0] == "[profile] fact 0"


@pytest.mark.asyncio
async def test_search_failure_returns_empty_list():
    class BrokenStore:
        async def asearch(self, *_a, **_kw):
            raise RuntimeError("oops")

    out = await recall(BrokenStore(), U, A1, "x")
    assert out == []
