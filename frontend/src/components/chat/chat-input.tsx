"use client";

import { ArrowUp, Square } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

import { AgentSelector } from "@/components/chat/agent-selector";
import { IconButton } from "@/components/ui/icon-button";
import { cn } from "@/lib/utils/cn";
import type { Agent } from "@/types/agent";

interface ChatInputProps {
  agents: Agent[];
  selectedAgentIds: string[];
  onSelectedAgentsChange: (ids: string[]) => void;
  onSend: (text: string) => void;
  onStop: () => void;
  streaming: boolean;
  autoFocus?: boolean;
}

const MIN_ROWS = 1;
const MAX_ROWS = 8;
const LINE_HEIGHT_PX = 22;

/**
 * Composite input: agent-selector row + textarea + send/stop button.
 *
 * - Enter submits; Shift+Enter inserts a newline (standard chat UX).
 * - Send disabled until at least one agent is selected and text is non-empty.
 * - While `streaming`, the send button turns into a stop button.
 * - Textarea grows to fit content up to ~8 lines, then scrolls.
 */
export function ChatInput({
  agents,
  selectedAgentIds,
  onSelectedAgentsChange,
  onSend,
  onStop,
  streaming,
  autoFocus,
}: ChatInputProps) {
  const t = useTranslations("chat");
  const [text, setText] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (autoFocus) textareaRef.current?.focus();
  }, [autoFocus]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const capped = Math.min(el.scrollHeight, MAX_ROWS * LINE_HEIGHT_PX + 20);
    el.style.height = `${Math.max(
      capped,
      MIN_ROWS * LINE_HEIGHT_PX + 20,
    )}px`;
  }, [text]);

  const trimmed = text.trim();
  const canSendBase = trimmed.length > 0 && selectedAgentIds.length > 0;
  const canSend = canSendBase && !streaming;

  const submit = () => {
    if (!canSend) return;
    onSend(trimmed);
    setText("");
  };

  const onKeyDown = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  };

  const showRequired =
    selectedAgentIds.length === 0 && trimmed.length > 0 && !streaming;

  return (
    <div className="flex flex-col gap-2 rounded-(--radius-card) border border-border-01 bg-background-tint p-2 shadow-(--shadow-card)">
      <div className="px-1 pt-0.5">
        <AgentSelector
          agents={agents}
          selectedIds={selectedAgentIds}
          onChange={onSelectedAgentsChange}
          disabled={streaming}
        />
      </div>

      <div className="flex items-end gap-2">
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
          placeholder={t("inputPlaceholder")}
          rows={MIN_ROWS}
          className={cn(
            "flex-1 resize-none bg-transparent px-2 py-2 text-sm text-text-05 outline-none",
            "placeholder:text-text-01",
            "disabled:cursor-not-allowed disabled:opacity-60",
          )}
          aria-label={t("inputPlaceholder")}
        />
        {streaming ? (
          <IconButton
            aria-label={t("stop")}
            icon={Square}
            variant="ghost"
            onClick={onStop}
            className="h-9 w-9 bg-accent text-accent-foreground hover:bg-accent-hover hover:text-accent-foreground"
          />
        ) : (
          <IconButton
            aria-label={t("send")}
            icon={ArrowUp}
            onClick={submit}
            disabled={!canSend}
            className={cn(
              "h-9 w-9",
              canSend
                ? "bg-accent text-accent-foreground hover:bg-accent-hover hover:text-accent-foreground"
                : "",
            )}
          />
        )}
      </div>

      {showRequired ? (
        <p className="px-2 pb-0.5 text-xs text-text-03">
          {t("agentSelector.required")}
        </p>
      ) : null}
    </div>
  );
}
