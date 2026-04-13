"""LangGraph graph definition for the Round Table agent."""

from typing import Any

from langgraph.graph import END, StateGraph

from src.agents.round_table.nodes import moderator_node, participant_node, summary_node
from src.agents.round_table.state import RoundTableState

MAX_ROUNDS = 3


def should_continue(state: RoundTableState) -> str:
    """Decide whether to continue the discussion or summarize."""
    if state["round_number"] >= MAX_ROUNDS:
        return "summarize"
    if not state["participants"]:
        return "summarize"
    return "next_participant"


def get_next_speaker(state: RoundTableState) -> dict:
    """Rotate to the next participant."""
    participants = state["participants"]
    current_idx = (
        participants.index(state["current_speaker"])
        if state["current_speaker"] in participants
        else -1
    )
    next_idx = (current_idx + 1) % len(participants)
    return {"current_speaker": participants[next_idx]}


def build_graph() -> StateGraph:
    """Construct and compile the Round Table discussion graph."""
    graph = StateGraph(RoundTableState)

    # Add nodes
    graph.add_node("moderator", moderator_node)
    graph.add_node("rotate_speaker", get_next_speaker)
    graph.add_node("participant", participant_node)
    graph.add_node("summary", summary_node)

    # Entry point
    graph.set_entry_point("moderator")

    # Edges
    graph.add_conditional_edges(
        "moderator",
        should_continue,
        {
            "next_participant": "rotate_speaker",
            "summarize": "summary",
        },
    )
    graph.add_edge("rotate_speaker", "participant")
    graph.add_edge("participant", "moderator")
    graph.add_edge("summary", END)

    return graph


def compile_graph(checkpointer: Any = None):
    """Compile the graph, optionally with a checkpointer for persistent state."""
    return build_graph().compile(checkpointer=checkpointer)


# Pre-compiled graph without checkpointer (for simple/test usage)
round_table_graph = compile_graph()
