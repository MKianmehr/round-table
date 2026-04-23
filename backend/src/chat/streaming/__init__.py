"""Streaming layer — Vercel AI SDK UI Message Stream Protocol v1.

Strict module boundaries (enforced by imports, verified during code review):

  protocol.py   ← Pydantic part models. No FastAPI, no LangGraph.
  encoder.py    ← Part → SSE bytes. No FastAPI, no LangGraph.
  emitter.py    ← Queue-backed ergonomic API. No FastAPI, no LangGraph.
  blocks.py     ← Provider chunk normalization. No FastAPI.
  adapter.py    ← The ONLY module that imports BOTH LangGraph AND protocol.
  response.py   ← The ONLY module that imports FastAPI from this layer.

The orchestrator emits abstract domain events via ``get_stream_writer`` like
``{"type": "agent_start", ...}`` — NEVER protocol parts. The adapter is the
only translator.
"""

from src.chat.streaming.emitter import Emitter
from src.chat.streaming.protocol import (
    DataPart,
    ErrorPart,
    FinishPart,
    FinishStepPart,
    ReasoningDeltaPart,
    ReasoningEndPart,
    ReasoningStartPart,
    StartPart,
    StartStepPart,
    TextDeltaPart,
    TextEndPart,
    TextStartPart,
    ToolInputAvailablePart,
    ToolInputStartPart,
    ToolOutputAvailablePart,
)
from src.chat.streaming.response import make_streaming_response

__all__ = [
    "DataPart",
    "Emitter",
    "ErrorPart",
    "FinishPart",
    "FinishStepPart",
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
    "make_streaming_response",
]
