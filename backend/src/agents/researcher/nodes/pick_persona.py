from typing import cast

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from src.agents.researcher.prompts import (
    DEFAULT_PERSONA_NAME,
    DEFAULT_PERSONA_ROLE,
    PERSONA_INSTRUCTIONS,
)
from src.agents.researcher.state import ResearchState
from src.llm.factory import strategic_llm
from src.llm.retry import with_retry


class Persona(BaseModel):
    server: str = Field(
        description="Short agent name with emoji, e.g. '💰 Finance Agent'"
    )
    agent_role_prompt: str = Field(
        description="System prompt describing the agent's role and style"
    )


async def pick_persona(state: ResearchState) -> dict:
    llm = strategic_llm().with_structured_output(Persona)
    messages = [
        SystemMessage(content=PERSONA_INSTRUCTIONS),
        HumanMessage(content=f"task: {state['query']}"),
    ]

    try:
        persona = cast(Persona, await with_retry(lambda: llm.ainvoke(messages)))
    except Exception as exc:
        print(f"Failed to pick persona: {exc}")
        return {"agent": DEFAULT_PERSONA_NAME, "role": DEFAULT_PERSONA_ROLE}

    return {"agent": persona.server, "role": persona.agent_role_prompt}
