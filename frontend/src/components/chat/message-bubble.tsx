"use client";

import { useTranslations } from "next-intl";

import { AgentAvatar } from "@/components/chat/agent-avatar";
import { Markdown } from "@/components/chat/markdown";
import { cn } from "@/lib/utils/cn";
import type { UiAgentMessage, UiMessage, UiUserMessage } from "@/types/chat";

interface MessageBubbleProps {
  message: UiMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  if (message.role === "user") {
    return <UserBubble message={message} />;
  }
  return <AgentBubble message={message} />;
}

function UserBubble({ message }: { message: UiUserMessage }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[min(42rem,85%)] rounded-(--radius-card) bg-accent px-4 py-2.5 text-sm text-accent-foreground">
        <p className="whitespace-pre-wrap break-words">{message.text}</p>
      </div>
    </div>
  );
}

function AgentBubble({ message }: { message: UiAgentMessage }) {
  const t = useTranslations("chat");
  const isEmpty = message.text.length === 0 && message.streaming;
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center gap-2">
        <AgentAvatar
          name={message.agent.name}
          icon={message.agent.icon}
          size="sm"
        />
        <span className="text-xs font-semibold text-text-05">
          {message.agent.name}
        </span>
        {message.streaming ? (
          <span className="text-xs text-text-01">{t("typing")}</span>
        ) : null}
      </div>

      <div
        className={cn(
          "ml-9 max-w-[min(48rem,calc(100%-2.25rem))] rounded-(--radius-card) border border-border-01 bg-background-tint px-4 py-2.5 text-sm text-text-05",
          message.error && "border-error bg-error-bg text-error",
        )}
      >
        {isEmpty ? (
          <TypingDots />
        ) : (
          <>
            <Markdown>{message.text}</Markdown>
            {message.streaming ? <StreamingCursor /> : null}
          </>
        )}
        {message.error ? (
          <p className="mt-1 text-xs">{message.error}</p>
        ) : null}
      </div>
    </div>
  );
}

function TypingDots() {
  return (
    <span
      aria-hidden
      className="inline-flex items-center gap-1 py-0.5 text-text-01"
    >
      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />
      <span
        className="h-1.5 w-1.5 animate-pulse rounded-full bg-current"
        style={{ animationDelay: "150ms" }}
      />
      <span
        className="h-1.5 w-1.5 animate-pulse rounded-full bg-current"
        style={{ animationDelay: "300ms" }}
      />
    </span>
  );
}

function StreamingCursor() {
  return (
    <span
      aria-hidden
      className="ml-0.5 inline-block h-[1em] w-[2px] translate-y-[2px] animate-pulse bg-current align-middle"
    />
  );
}
