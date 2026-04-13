"""Tools available to the Round Table agent."""

from langchain_core.tools import tool


@tool
def search_knowledge_base(query: str) -> str:
    """Search the internal knowledge base for relevant information.

    Args:
        query: The search query.

    Returns:
        Relevant context from the knowledge base.
    """
    # TODO: integrate with your vector store / retrieval pipeline
    return f"[Knowledge base results for: {query}]"


@tool
def save_decision(decision: str, rationale: str) -> str:
    """Record a decision made during the round-table discussion.

    Args:
        decision: The decision that was made.
        rationale: Why this decision was made.

    Returns:
        Confirmation that the decision was saved.
    """
    # TODO: persist to database
    return f"Decision saved: {decision}"
