"""Dedupe-on-write semantics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from src.memory.schema import MemoryValue
from src.memory.writer import save_memory


@dataclass
class FakeHit:
    key: str
    value: dict
    score: float
    namespace: tuple = ()


class FakeStore:
    def __init__(self, search_returns: list[FakeHit]):
        self._search_returns = search_returns
        self.put_calls: list[tuple[tuple, str, dict]] = []

    async def asearch(self, namespace, *, query, limit=10, refresh_ttl=False):
        return self._search_returns

    async def aput(self, namespace, *, key, value):
        self.put_calls.append((namespace, key, value))


@pytest.mark.asyncio
async def test_high_score_hit_updates_in_place():
    existing = FakeHit(
        key="abc-123", value={"text": "user works in finance"}, score=0.94
    )
    store = FakeStore([existing])
    ns = ("users", "u1", "profile")
    value = MemoryValue(text="user works in finance industry")

    key = await save_memory(store, ns, value)

    assert key == "abc-123"
    assert len(store.put_calls) == 1
    used_ns, used_key, payload = store.put_calls[0]
    assert used_ns == ns
    assert used_key == "abc-123"
    # text from the new value wins; embed_model populated
    assert payload["text"] == "user works in finance industry"
    assert payload["embed_model"]


@pytest.mark.asyncio
async def test_low_score_hit_inserts_fresh_key():
    existing = FakeHit(key="abc-123", value={"text": "totally different"}, score=0.30)
    store = FakeStore([existing])
    ns = ("users", "u1", "profile")
    value = MemoryValue(text="this is novel")

    key = await save_memory(store, ns, value)

    assert key != "abc-123"
    assert len(store.put_calls) == 1
    used_ns, used_key, _ = store.put_calls[0]
    assert used_ns == ns
    assert used_key == key


@pytest.mark.asyncio
async def test_no_hits_inserts_fresh_key():
    store = FakeStore([])
    key = await save_memory(
        store, ("users", "u1", "profile"), MemoryValue(text="brand new")
    )
    assert key
    assert len(store.put_calls) == 1


@pytest.mark.asyncio
async def test_search_failure_falls_through_to_insert():
    class BrokenStore(FakeStore):
        async def asearch(self, *_a, **_kw):
            raise RuntimeError("network down")

    store: Any = BrokenStore([])
    key = await save_memory(
        store, ("users", "u1", "profile"), MemoryValue(text="resilient")
    )
    assert key
    assert len(store.put_calls) == 1
