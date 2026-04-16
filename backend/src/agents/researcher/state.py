import operator
from typing import Annotated, NotRequired, Required, TypedDict

from pydantic import BaseModel, Field


class ResearchState(TypedDict, total=False):
    query: Required[str]
    agent: str
    role: str
    subqueries: list[str]
    context: Annotated[list[str], operator.add]
    report: str

    total_words: NotRequired[int]
    report_format: NotRequired[str]
    tone: NotRequired[str]
    language: NotRequired[str]


class SubqueryState(TypedDict):
    query: str
    subquery: str


class SubqueryList(BaseModel):
    subqueries: list[str] = Field(
        description="3-5 focused sub-queries that together cover the research question",
        min_length=1,
        max_length=10,
    )
