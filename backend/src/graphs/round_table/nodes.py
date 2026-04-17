"""Node functions for the Round Table agent graph.

Session strategy (SurfSense pattern):
  - Load DB data with get_session(), then release connection
  - Call LLM with NO connection held
  - Save results with shielded_session() (cancel-safe)
"""

from langchain_core.messages import AIMessage, SystemMessage

from src.graphs.round_table.prompts import (
    MODERATOR_SYSTEM,
    PARTICIPANT_SYSTEM,
    SUMMARY_SYSTEM,
)
from src.graphs.round_table.state import RoundTableState
from src.llm.factory import smart_llm


async def moderator_node(state: RoundTableState) -> dict:
    """The moderator introduces the topic or moves to the next round."""
    llm = smart_llm()
    messages = [SystemMessage(content=MODERATOR_SYSTEM), *state["messages"]]
    response = await llm.ainvoke(messages)
    return {
        "messages": [response],
        "round_number": state["round_number"] + 1,
    }


async def participant_node(state: RoundTableState) -> dict:
    """A participant contributes to the discussion."""
    llm = smart_llm()
    speaker = state["current_speaker"]
    system = PARTICIPANT_SYSTEM.format(name=speaker, topic=state["topic"])
    messages = [SystemMessage(content=system), *state["messages"]]
    response = await llm.ainvoke(messages)
    return {
        "messages": [AIMessage(content=response.content, name=speaker)],
    }


async def summary_node(state: RoundTableState) -> dict:
    """Produce a final summary of the discussion."""
    llm = smart_llm()
    messages = [SystemMessage(content=SUMMARY_SYSTEM), *state["messages"]]
    response = await llm.ainvoke(messages)
    return {
        "summary": response.content,
        "messages": [response],
    }
