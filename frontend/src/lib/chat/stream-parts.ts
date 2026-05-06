/**
 * Vercel AI SDK UI Message Stream Protocol v1 — client-side types.
 *
 * Mirrors the Pydantic models in `backend/src/chat/streaming/protocol.py`.
 * Only the parts we actually consume (or must traverse without crashing)
 * are enumerated; unknown types fall through to `UnknownPart`.
 */

export interface StartPart {
  type: "start";
  messageId?: string;
  messageMetadata?: unknown;
}

export interface StartStepPart {
  type: "start-step";
}

export interface FinishStepPart {
  type: "finish-step";
}

export interface FinishPart {
  type: "finish";
  finishReason?:
    | "stop"
    | "length"
    | "content-filter"
    | "tool-calls"
    | "error"
    | "other";
  messageMetadata?: unknown;
}

export interface AbortPart {
  type: "abort";
  reason?: string;
}

export interface ErrorPart {
  type: "error";
  errorText: string;
}

export interface TextStartPart {
  type: "text-start";
  id: string;
}

export interface TextDeltaPart {
  type: "text-delta";
  id: string;
  delta: string;
}

export interface TextEndPart {
  type: "text-end";
  id: string;
}

export interface ReasoningStartPart {
  type: "reasoning-start";
  id: string;
}

export interface ReasoningDeltaPart {
  type: "reasoning-delta";
  id: string;
  delta: string;
}

export interface ReasoningEndPart {
  type: "reasoning-end";
  id: string;
}

export interface ToolInputStartPart {
  type: "tool-input-start";
  toolCallId: string;
  toolName: string;
}

export interface ToolInputAvailablePart {
  type: "tool-input-available";
  toolCallId: string;
  toolName: string;
  input: unknown;
}

export interface ToolOutputAvailablePart {
  type: "tool-output-available";
  toolCallId: string;
  output: unknown;
}

/** Agent-attribution payload emitted immediately before `text-start`. Its
 *  `id` equals the upcoming text block's `id`, so we use it to create the
 *  UiMessage for the correct bubble and correlate deltas. */
export interface AgentTypingDataPart {
  type: "data-agent-typing";
  id: string;
  data: { agent_id: string; agent_name: string };
  transient?: boolean;
}

/** Informational. Emitted after `text-end` / `finish-step`. */
export interface AgentDoneDataPart {
  type: "data-agent-done";
  data: { agent_id: string; agent_name: string };
  transient?: boolean;
}

/** Memory-recall / compaction notice. Consumed, not rendered. */
export interface MemoryDataPart {
  type: "data-memory";
  data: { kind: string; agent_id: string; count: number };
  transient?: boolean;
}

/** Anything the server emitted that we don't handle. Safely ignored. */
export interface UnknownPart {
  type: string;
  [key: string]: unknown;
}

export type StreamPart =
  | StartPart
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
  | AgentTypingDataPart
  | AgentDoneDataPart
  | MemoryDataPart
  | UnknownPart;
