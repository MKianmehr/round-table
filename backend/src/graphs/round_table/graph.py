"""Round-table orchestrator graph.

Custom ``StateGraph`` (not the prebuilt supervisor/handoffs/swarm) that
cycles ``router`` → ``compress`` → ``speak`` → ``router`` until the round
queue is exhausted and ``rounds_left == 0``.

The orchestrator never queries the DB — runtimes + the summarizer LLM
come in via ``context`` at invoke time, while user_id/thread_id live on
state. See :class:`RTContext` / :class:`RTState` in ``state.py``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.graphs.round_table.nodes.compress import compress
from src.graphs.round_table.nodes.router import router
from src.graphs.round_table.nodes.speak import speak
from src.graphs.round_table.state import RTContext, RTState

if TYPE_CHECKING:
    from src.core.resources import Resources


def build_orchestrator(resources: Resources) -> CompiledStateGraph:
    """Compile the round-table graph once. Call from the FastAPI lifespan."""
    graph = StateGraph(RTState, context_schema=RTContext)
    graph.add_node("router", router)
    graph.add_node("compress", compress)
    graph.add_node("speak", speak)

    graph.set_entry_point("router")
    graph.add_conditional_edges(
        "router",
        _route_after_router,
        {"compress": "compress", END: END},
    )
    graph.add_edge("compress", "speak")
    graph.add_edge("speak", "router")

    return graph.compile(
        checkpointer=resources.checkpointer,
        store=resources.store,
    )


def _route_after_router(state: RTState) -> str:
    queue = state.get("queue") or []
    rounds_left = state.get("rounds_left", 0)
    if not queue and rounds_left == 0:
        return END
    return "compress"
