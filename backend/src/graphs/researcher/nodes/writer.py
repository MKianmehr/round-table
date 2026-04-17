from datetime import date
from typing import cast

from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate

from src.graphs.researcher.prompts import REPORT_SYSTEM_PROMPT, REPORT_USER_PROMPT
from src.graphs.researcher.state import ResearchState
from src.llm.config import get_settings
from src.llm.factory import smart_llm
from src.llm.retry import with_retry


async def write_report(state: ResearchState) -> dict:
    settings = get_settings()
    context_list = state.get("context", [])
    context_str = "\n\n".join(context_list).strip()

    if not context_str:
        context_str = (
            "NO RESEARCH INFORMATION WAS SUCCESSFULLY COLLECTED. "
            "State this clearly in the report and explain that a definitive answer "
            "cannot be provided from the available sources."
        )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", REPORT_SYSTEM_PROMPT),
            ("user", REPORT_USER_PROMPT),
        ]
    )

    messages = prompt.format_messages(
        persona=state.get("role", ""),
        context=context_str,
        query=state["query"],
        total_words=state.get("total_words", settings.DEFAULT_TOTAL_WORDS),
        report_format=state.get("report_format", settings.DEFAULT_REPORT_FORMAT),
        tone=state.get("tone", settings.DEFAULT_TONE),
        language=state.get("language", settings.DEFAULT_LANGUAGE),
        today=date.today().isoformat(),
    )

    llm = smart_llm(temperature=0.35)
    response = cast(AIMessage, await with_retry(lambda: llm.ainvoke(messages)))

    return {"report": response.content}
