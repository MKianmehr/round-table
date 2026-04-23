"""Long-term memory layer.

Public surface:
  - :mod:`namespaces` — tuple helpers for visibility (shared vs private)
  - :mod:`schema`     — ``MemoryValue`` and ``MemoryContext``
  - :mod:`reader`     — ``recall`` (one-shot prefix search + Python-side filter)
  - :mod:`writer`     — ``save_memory`` with dedupe-on-write
  - :mod:`tools`      — ``build_memory_tools`` closures for agent runtimes
  - :mod:`extractor`  — background fact extraction (called from ARQ)

Nothing in this package imports from routers or workers (layer boundary).
"""
