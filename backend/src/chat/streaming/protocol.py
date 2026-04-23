"""Vercel AI SDK UI Message Stream Protocol v1 — Pydantic part models.

Field names + shapes verified from ``packages/ai/src/ui-message-stream/
ui-message-chunks.ts`` in ``vercel/ai`` (the Zod strictObject schemas).

No FastAPI, LangGraph, or other framework imports here — pure data.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# ── Lifecycle ──────────────────────────────────────────────────


class StartPart(BaseModel):
    type: Literal["start"] = "start"
    messageId: str | None = None
    messageMetadata: Any | None = None


class StartStepPart(BaseModel):
    type: Literal["start-step"] = "start-step"


class FinishStepPart(BaseModel):
    type: Literal["finish-step"] = "finish-step"


class FinishPart(BaseModel):
    type: Literal["finish"] = "finish"
    finishReason: (
        Literal["stop", "length", "content-filter", "tool-calls", "error", "other"]
        | None
    ) = None
    messageMetadata: Any | None = None


class AbortPart(BaseModel):
    type: Literal["abort"] = "abort"
    reason: str | None = None


class ErrorPart(BaseModel):
    type: Literal["error"] = "error"
    errorText: str


# ── Text ───────────────────────────────────────────────────────


class TextStartPart(BaseModel):
    type: Literal["text-start"] = "text-start"
    id: str


class TextDeltaPart(BaseModel):
    type: Literal["text-delta"] = "text-delta"
    id: str
    delta: str


class TextEndPart(BaseModel):
    type: Literal["text-end"] = "text-end"
    id: str


# ── Reasoning ──────────────────────────────────────────────────


class ReasoningStartPart(BaseModel):
    type: Literal["reasoning-start"] = "reasoning-start"
    id: str


class ReasoningDeltaPart(BaseModel):
    type: Literal["reasoning-delta"] = "reasoning-delta"
    id: str
    delta: str


class ReasoningEndPart(BaseModel):
    type: Literal["reasoning-end"] = "reasoning-end"
    id: str


# ── Tools ──────────────────────────────────────────────────────


class ToolInputStartPart(BaseModel):
    type: Literal["tool-input-start"] = "tool-input-start"
    toolCallId: str
    toolName: str


class ToolInputAvailablePart(BaseModel):
    type: Literal["tool-input-available"] = "tool-input-available"
    toolCallId: str
    toolName: str
    input: Any


class ToolOutputAvailablePart(BaseModel):
    type: Literal["tool-output-available"] = "tool-output-available"
    toolCallId: str
    output: Any


# ── Data / custom ──────────────────────────────────────────────


class DataPart(BaseModel):
    """Generic ``data-<name>`` payload.

    ``transient=True`` means display-only (not persisted into message.parts).
    Spec rule of thumb: "no stable id -> treat as transient."
    """

    model_config = ConfigDict(extra="allow")

    # Pydantic stores ``type`` verbatim — routers/tests must set it to e.g.
    # "data-agent-typing" explicitly. Since the literal can be anything, we
    # don't constrain it beyond startswith("data-").
    type: str = Field(pattern=r"^data-.+$")
    data: Any
    id: str | None = None
    transient: bool | None = None


# ── Discriminated union ────────────────────────────────────────


Part = Annotated[
    StartPart
    | StartStepPart
    | FinishStepPart
    | FinishPart
    | AbortPart
    | ErrorPart
    | TextStartPart
    | TextDeltaPart
    | TextEndPart
    | ReasoningStartPart
    | ReasoningDeltaPart
    | ReasoningEndPart
    | ToolInputStartPart
    | ToolInputAvailablePart
    | ToolOutputAvailablePart
    | DataPart,
    Field(discriminator="type"),
]


__all__ = [
    "AbortPart",
    "DataPart",
    "ErrorPart",
    "FinishPart",
    "FinishStepPart",
    "Part",
    "ReasoningDeltaPart",
    "ReasoningEndPart",
    "ReasoningStartPart",
    "StartPart",
    "StartStepPart",
    "TextDeltaPart",
    "TextEndPart",
    "TextStartPart",
    "ToolInputAvailablePart",
    "ToolInputStartPart",
    "ToolOutputAvailablePart",
]
