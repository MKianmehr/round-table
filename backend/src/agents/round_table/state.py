"""State schema for the Round Table agent graph."""

from typing import Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class RoundTableState(TypedDict):
    """State passed between nodes in the round-table graph."""

    messages: Annotated[list[BaseMessage], add_messages]
    current_speaker: str
    participants: list[str]
    topic: str
    round_number: int
    summary: str
