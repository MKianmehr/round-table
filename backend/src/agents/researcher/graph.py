import asyncio
import uuid

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.agents.researcher.nodes.pick_persona import pick_persona
from src.agents.researcher.nodes.researcher import build_research_subgraph
from src.agents.researcher.nodes.writer import write_report
from src.agents.researcher.state import ResearchState
from src.llm.config import get_settings


def build_graph(checkpointer: BaseCheckpointSaver | None = None) -> CompiledStateGraph:
    research_subgraph = build_research_subgraph()

    g = StateGraph(ResearchState)
    g.add_node("pick_persona", pick_persona)
    g.add_node("conduct_research", research_subgraph)
    g.add_node("write_report", write_report)

    g.add_edge(START, "pick_persona")
    g.add_edge("pick_persona", "conduct_research")
    g.add_edge("conduct_research", "write_report")
    g.add_edge("write_report", END)

    return g.compile(checkpointer=checkpointer)


app = build_graph(checkpointer=MemorySaver())


async def main():
    settings = get_settings()
    thread_id = str(uuid.uuid4())
    query = "What is the capital of France?"
    config: RunnableConfig = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": settings.RECURSION_LIMIT,
        "run_name": "researcher_run",
    }
    result = await app.ainvoke({"query": query}, config=config)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
