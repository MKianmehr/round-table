"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { parseSse } from "@/lib/chat/stream-parser";
import type {
  AgentTypingDataPart,
  ErrorPart,
  StreamPart,
  TextDeltaPart,
} from "@/lib/chat/stream-parts";
import type { UiAgent, UiMessage } from "@/types/chat";

/** Payload for a single `send()` call. */
export interface SendArgs {
  text: string;
  agentIds: string[];
  agentsById: Map<string, UiAgent>;
  mode?: "ordered" | "supervised";
  maxRounds?: number;
}

export interface UseChatStreamOptions {
  threadId: string | null;
  initialMessages?: UiMessage[];
  /** Called once the first stream completes successfully for a brand-new
   *  thread — lets the page promote the URL and refresh server data. */
  onThreadCreated?: (threadId: string) => void;
  /** Called after each successful `finish`. */
  onFinish?: () => void;
}

interface UseChatStreamResult {
  messages: UiMessage[];
  streaming: boolean;
  error: string | null;
  send: (args: SendArgs) => Promise<void>;
  stop: () => void;
  setMessages: React.Dispatch<React.SetStateAction<UiMessage[]>>;
}

/**
 * Owns the streaming chat state machine. Consumes the SSE stream from
 * `/api/chat/stream`, translates Vercel AI SDK parts into per-agent
 * `UiMessage` bubbles, and exposes imperative `send` / `stop`.
 */
export function useChatStream({
  threadId,
  initialMessages = [],
  onThreadCreated,
  onFinish,
}: UseChatStreamOptions): UseChatStreamResult {
  const [messages, setMessages] = useState<UiMessage[]>(initialMessages);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const threadIdRef = useRef<string | null>(threadId);

  useEffect(() => {
    threadIdRef.current = threadId;
  }, [threadId]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
  }, []);

  const send = useCallback(
    async ({
      text,
      agentIds,
      agentsById,
      mode = "ordered",
      maxRounds = 1,
    }: SendArgs) => {
      if (streaming) return;
      if (!text.trim()) return;
      if (agentIds.length === 0) return;

      setError(null);

      const userMessageId = cryptoRandomId();
      const userMessage: UiMessage = {
        id: userMessageId,
        role: "user",
        text,
        createdAt: new Date().toISOString(),
      };

      const existingThreadId = threadIdRef.current;
      const isNewThread = existingThreadId === null;
      const chatId = existingThreadId ?? crypto.randomUUID();

      const priorMessages = messages;
      setMessages((prev) => [...prev, userMessage]);
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      const requestBody = buildRequestBody({
        chatId,
        priorMessages,
        newUserMessage: userMessage,
        agentIds,
        mode,
        maxRounds,
      });

      try {
        const response = await fetch("/api/chat/stream", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(requestBody),
          signal: controller.signal,
        });

        if (!response.ok) {
          if (response.status === 401) {
            window.location.href = "/auth/logout";
            return;
          }
          const detail = await response.text().catch(() => "");
          throw new Error(detail || `HTTP ${response.status}`);
        }
        if (!response.body) {
          throw new Error("empty_response_body");
        }

        await consumeStream(response.body, {
          agentsById,
          setMessages,
        });

        if (isNewThread) {
          threadIdRef.current = chatId;
          onThreadCreated?.(chatId);
        }
        onFinish?.();
      } catch (err) {
        if (isAbort(err)) {
          markTrailingStreamingDone(setMessages);
        } else {
          const message = err instanceof Error ? err.message : String(err);
          setError(message);
          markTrailingStreamingDone(setMessages, message);
        }
      } finally {
        setStreaming(false);
        abortRef.current = null;
      }
    },
    [messages, onFinish, onThreadCreated, streaming],
  );

  return { messages, streaming, error, send, stop, setMessages };
}

// ── helpers ────────────────────────────────────────────────────────

interface ConsumeArgs {
  agentsById: Map<string, UiAgent>;
  setMessages: React.Dispatch<React.SetStateAction<UiMessage[]>>;
}

async function consumeStream(
  body: ReadableStream<Uint8Array>,
  { agentsById, setMessages }: ConsumeArgs,
): Promise<void> {
  /** blockId = text-block id (same as data-agent-typing.id). */
  let currentBlockId: string | null = null;

  for await (const part of parseSse(body)) {
    applyPart(part, {
      agentsById,
      setMessages,
      getCurrentBlockId: () => currentBlockId,
      setCurrentBlockId: (id) => {
        currentBlockId = id;
      },
    });
  }
}

interface ApplyPartContext {
  agentsById: Map<string, UiAgent>;
  setMessages: React.Dispatch<React.SetStateAction<UiMessage[]>>;
  getCurrentBlockId: () => string | null;
  setCurrentBlockId: (id: string | null) => void;
}

function applyPart(part: StreamPart, ctx: ApplyPartContext): void {
  switch (part.type) {
    case "data-agent-typing":
      return handleAgentTyping(part as AgentTypingDataPart, ctx);
    case "text-delta":
      return handleTextDelta(part as TextDeltaPart, ctx);
    case "finish-step":
      return handleFinishStep(ctx);
    case "error":
      return handleError(part as ErrorPart, ctx);
    default:
      // Explicitly ignored: start, start-step, text-start, text-end, finish,
      // data-agent-done, data-memory, reasoning-*, tool-*, abort, and any
      // unknown types the server may emit.
      return;
  }
}

function handleAgentTyping(
  part: AgentTypingDataPart,
  ctx: ApplyPartContext,
): void {
  if (typeof part.id !== "string" || !part.data) return;
  const existing = ctx.agentsById.get(part.data.agent_id);
  const agent: UiAgent = {
    id: part.data.agent_id,
    name: part.data.agent_name || existing?.name || "Agent",
    icon: existing?.icon ?? null,
  };
  ctx.setCurrentBlockId(part.id);
  ctx.setMessages((prev) => [
    ...prev,
    {
      id: part.id,
      role: "assistant",
      agent,
      text: "",
      streaming: true,
      createdAt: new Date().toISOString(),
    },
  ]);
}

function handleTextDelta(part: TextDeltaPart, ctx: ApplyPartContext): void {
  if (typeof part.id !== "string" || typeof part.delta !== "string") return;
  ctx.setMessages((prev) =>
    prev.map((m) =>
      m.role === "assistant" && m.id === part.id
        ? { ...m, text: m.text + part.delta }
        : m,
    ),
  );
}

function handleFinishStep(ctx: ApplyPartContext): void {
  const id = ctx.getCurrentBlockId();
  if (!id) return;
  ctx.setMessages((prev) =>
    prev.map((m) =>
      m.role === "assistant" && m.id === id ? { ...m, streaming: false } : m,
    ),
  );
}

function handleError(part: ErrorPart, ctx: ApplyPartContext): void {
  const text =
    typeof part.errorText === "string" ? part.errorText : "stream_error";
  ctx.setMessages((prev) => {
    const last = prev[prev.length - 1];
    if (!last || last.role !== "assistant" || !last.streaming) return prev;
    return prev.map((m, i) =>
      i === prev.length - 1 && m.role === "assistant"
        ? { ...m, streaming: false, error: text }
        : m,
    );
  });
}

function markTrailingStreamingDone(
  setMessages: React.Dispatch<React.SetStateAction<UiMessage[]>>,
  errorText?: string,
): void {
  setMessages((prev) =>
    prev.map((m, i) =>
      i === prev.length - 1 && m.role === "assistant" && m.streaming
        ? { ...m, streaming: false, error: errorText ?? m.error ?? null }
        : m,
    ),
  );
}

function cryptoRandomId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return Math.random().toString(36).slice(2);
}

function isAbort(err: unknown): boolean {
  return (
    (err instanceof DOMException && err.name === "AbortError") ||
    (err instanceof Error && err.name === "AbortError")
  );
}

interface BuildBodyArgs {
  chatId: string;
  priorMessages: UiMessage[];
  newUserMessage: UiMessage;
  agentIds: string[];
  mode: "ordered" | "supervised";
  maxRounds: number;
}

function buildRequestBody({
  chatId,
  priorMessages,
  newUserMessage,
  agentIds,
  mode,
  maxRounds,
}: BuildBodyArgs) {
  const messages = [...priorMessages, newUserMessage].map((m) => ({
    id: m.id,
    role: m.role === "assistant" ? "assistant" : "user",
    parts: [{ type: "text", text: m.text }],
  }));
  return {
    id: chatId,
    messages,
    agent_ids: agentIds,
    mode,
    max_rounds: maxRounds,
  };
}
