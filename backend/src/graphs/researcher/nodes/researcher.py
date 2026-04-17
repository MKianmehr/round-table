# ruff: noqa: ERA001
from typing import cast

from langchain_community.document_loaders import WebBaseLoader
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_tavily import TavilySearch
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from src.graphs.researcher.prompts import subquery_prompt
from src.graphs.researcher.state import ResearchState, SubqueryList, SubqueryState
from src.llm.config import get_settings
from src.llm.factory import strategic_llm
from src.llm.retry import with_retry


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


async def plan_subqueries(state: ResearchState) -> dict:
    settings = get_settings()
    n_new = max(settings.MAX_SUBQUERIES - 1, 1)
    prompt = subquery_prompt(num_queries=n_new)

    llm = strategic_llm().with_structured_output(SubqueryList)
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(
            content=(
                f"Query: {state['query']}\n"
                f"Persona: {state.get('agent', 'research agent')}\n"
                f"Role: {state.get('role', '')}"
            )
        ),
    ]

    try:
        result = cast(SubqueryList, await with_retry(lambda: llm.ainvoke(messages)))
    except Exception as exc:
        print(f"Failed to plan subqueries: {exc}")
        return {"subqueries": [state["query"]]}

    merged = _dedupe_preserve_order([*result.subqueries, state["query"]])
    capped = merged[: settings.MAX_SUBQUERIES]
    return {"subqueries": capped}


def fan_out_subqueries(state: ResearchState) -> list[Send]:
    return [
        Send("research_one", {"query": state["query"], "subquery": sq})
        for sq in state.get("subqueries", [])
    ]


async def _search(subquery: str) -> list[str]:
    settings = get_settings()
    search = TavilySearch(
        max_results=settings.SEARCH_RESULTS_PER_SUBQUERY,
        include_raw_content=False,
    )
    try:
        results = await with_retry(lambda: search.ainvoke({"query": subquery}))
    except Exception as exc:
        print(f"Failed to search {subquery}: {exc}")
        return []

    # TavilySearch has handle_tool_error=True, so ToolExceptions (e.g. empty
    # results) are returned as a string rather than raised.
    if not isinstance(results, dict):
        print(f"Tavily returned no usable results for {subquery!r}: {results}")
        return []

    return [
        r["url"]
        for r in results.get("results", [])
        if isinstance(r, dict) and r.get("url")
    ]


async def _scrape(urls: list[str]) -> list[Document]:
    if not urls:
        return []
    settings = get_settings()
    loader = WebBaseLoader(
        urls,
        continue_on_failure=True,
        requests_per_second=settings.SCRAPE_REQUESTS_PER_SECOND,
        show_progress=False,
        header_template={"User-Agent": "researcher-agent/0.1 (+https://github.com/)"},
    )
    loader.requests_kwargs = {"timeout": settings.SCRAPE_TIMEOUT_SECONDS}

    try:
        docs = [doc async for doc in loader.alazy_load()]
    except Exception as exc:
        print(f"Failed to scrape {urls}: {exc}")
        return []

    failed = len(urls) - len(docs)
    if failed > 0:
        print(f"Failed to scrape {failed} URLs")
    return docs


async def _compress(subquery: str, docs: list[Document]) -> str:
    if not docs:
        return ""
    settings = get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )
    chunks = splitter.split_documents(docs)
    if not chunks:
        return ""

    try:
        # store = InMemoryVectorStore.from_documents(
        #     chunks, OpenAIEmbeddings(model=settings.EMBEDDING_MODEL)
        # )
        embeddings = OpenAIEmbeddings(model=settings.EMBEDDING_MODEL)
        store = PineconeVectorStore(
            index_name=settings.PINECONE_RESEARCHER_INDEX_NAME, embedding=embeddings
        )
        await store.aadd_documents(chunks)

        top = await with_retry(
            lambda: store.asimilarity_search(
                subquery, k=settings.TOP_CHUNKS_PER_SUBQUERY
            )
        )
    except Exception as exc:
        print(f"Failed to compress {subquery}: {exc}")
        return ""

    return "\n\n".join(d.page_content for d in top)


async def research_one(state: SubqueryState) -> dict:
    sq = state["subquery"]

    urls = await _search(sq)
    docs = await _scrape(urls)
    compressed = await _compress(sq, docs)

    if not compressed:
        return {"context": []}

    return {"context": [f"## Sub-query: {sq}\n{compressed}"]}


def build_research_subgraph() -> CompiledStateGraph:
    g = StateGraph(ResearchState)
    g.add_node("plan_subqueries", plan_subqueries)
    g.add_node("research_one", research_one)

    g.add_edge(START, "plan_subqueries")
    g.add_conditional_edges("plan_subqueries", fan_out_subqueries, ["research_one"])
    g.add_edge("research_one", END)

    return g.compile()
