"""FastAPI lifespan: build shared resources + compile the orchestrator once."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.graph.state import CompiledStateGraph

from src.core.config import get_settings
from src.core.resources import build_resources, close_resources

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    resources = await build_resources(settings)
    app.state.resources = resources

    # Compile orchestrator once; reused across all requests.
    # Import here to avoid importing LangGraph at module-load time.
    from src.graphs.round_table import build_orchestrator

    app.state.orchestrator: CompiledStateGraph = build_orchestrator(resources)
    logger.info("Orchestrator compiled")

    try:
        yield
    finally:
        await close_resources(resources)
        logger.info("Resources closed")
