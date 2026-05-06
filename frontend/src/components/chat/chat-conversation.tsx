"use client";

import { useTranslations } from "next-intl";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { replaceThreadAgentsAction } from "@/app/app/chat/actions";
import { ChatInput } from "@/components/chat/chat-input";
import { MessageList } from "@/components/chat/message-list";
import { buttonClassName } from "@/components/ui/button-classes";
import { ErrorAlert } from "@/components/ui/error-alert";
import { useChatStream } from "@/hooks/use-chat-stream";
import { ROUTES } from "@/lib/config";
import type { Agent } from "@/types/agent";
import type { UiAgent, UiMessage } from "@/types/chat";

interface ChatConversationProps {
  threadId: string | null;
  agents: Agent[];
  initialMessages?: UiMessage[];
  initialSelectedAgentIds?: string[];
}

/**
 * Owns the conversation surface: message list + input + streaming state.
 *
 * Renders the same tree under `/app/chat` and `/app/chat/[threadId]` so
 * navigation between the two (after the first send) doesn't remount and
 * lose streaming state. When a brand-new chat finishes, we promote the URL
 * via `history.replaceState` (not `router.replace`) and call
 * `router.refresh()` so the Server Component sidebar picks up the new
 * thread.
 */
export function ChatConversation({
  threadId,
  agents,
  initialMessages = [],
  initialSelectedAgentIds = [],
}: ChatConversationProps) {
  const t = useTranslations("chat");
  const router = useRouter();
  const [selectedAgentIds, setSelectedAgentIds] = useState<string[]>(
    initialSelectedAgentIds,
  );
  /** Tracks the thread we're "attached" to — starts as the prop value, and
   *  flips to the newly-minted UUID once the first stream lands. Used as the
   *  target for roster-sync calls to the backend. */
  const [currentThreadId, setCurrentThreadId] = useState<string | null>(
    threadId,
  );
  /** Last agent-id set we know the server has persisted. Suppresses
   *  redundant roster syncs on re-render. */
  const [persistedAgentIds, setPersistedAgentIds] = useState<Set<string>>(
    () => new Set(initialSelectedAgentIds),
  );
  /** Tracks which `threadId` prop we last initialized state from.
   *  Reset-on-prop-change is expressed as setState-during-render (the
   *  React-canonical pattern for "derive state from a prop") rather than a
   *  `useEffect`, so `router.refresh()` handing us a new array reference
   *  for `initialSelectedAgentIds` on the same thread doesn't clobber
   *  in-flight user edits. */
  const [hydratedFromThreadId, setHydratedFromThreadId] = useState<
    string | null
  >(threadId);
  if (hydratedFromThreadId !== threadId) {
    setHydratedFromThreadId(threadId);
    setCurrentThreadId(threadId);
    setSelectedAgentIds(initialSelectedAgentIds);
    setPersistedAgentIds(new Set(initialSelectedAgentIds));
  }

  const agentsById = useMemo<Map<string, UiAgent>>(() => {
    const map = new Map<string, UiAgent>();
    for (const a of agents) {
      map.set(a.id, { id: a.id, name: a.name, icon: a.icon });
    }
    return map;
  }, [agents]);

  const onThreadCreated = useCallback(
    (id: string) => {
      setCurrentThreadId(id);
      if (typeof window !== "undefined") {
        window.history.replaceState(null, "", ROUTES.chatThread(id));
      }
    },
    [],
  );

  const onFinish = useCallback(() => {
    router.refresh();
  }, [router]);

  const { messages, streaming, error, send, stop } = useChatStream({
    threadId,
    initialMessages,
    onThreadCreated,
    onFinish,
  });

  // Sync the roster to the backend's junction table whenever the selection
  // diverges from what's persisted. Debounced so a flurry of pill toggles
  // collapses to one PUT. Runs for brand-new threads the moment
  // `onThreadCreated` sets `currentThreadId`, so a refresh brings the roster
  // back even if the user never toggles again.
  useEffect(() => {
    if (!currentThreadId) return;
    const desired = new Set(selectedAgentIds);
    if (setsEqual(desired, persistedAgentIds)) return;

    const handle = window.setTimeout(() => {
      void syncRoster(currentThreadId, selectedAgentIds).then((ok) => {
        if (ok) setPersistedAgentIds(desired);
      });
    }, 300);
    return () => window.clearTimeout(handle);
  }, [currentThreadId, selectedAgentIds, persistedAgentIds]);

  const handleSend = (text: string) => {
    void send({ text, agentIds: selectedAgentIds, agentsById });
  };

  const showEmpty = messages.length === 0;
  const hasAgents = agents.length > 0;

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      {showEmpty ? (
        <EmptyHero hasAgents={hasAgents} />
      ) : (
        <MessageList messages={messages} streaming={streaming} />
      )}

      <div className="border-t border-border-01 bg-background">
        <div className="mx-auto w-full max-w-3xl px-4 pb-4 pt-3">
          {error ? (
            <div className="pb-2">
              <ErrorAlert>{t("errors.streamFailed")}</ErrorAlert>
            </div>
          ) : null}
          {hasAgents ? (
            <ChatInput
              agents={agents}
              selectedAgentIds={selectedAgentIds}
              onSelectedAgentsChange={setSelectedAgentIds}
              onSend={handleSend}
              onStop={stop}
              streaming={streaming}
              autoFocus
            />
          ) : (
            <NoAgentsHint />
          )}
        </div>
      </div>
    </div>
  );
}

function EmptyHero({ hasAgents }: { hasAgents: boolean }) {
  const t = useTranslations("chat");
  return (
    <div className="flex flex-1 items-center justify-center overflow-y-auto px-4 py-12">
      <div className="flex max-w-md flex-col items-center gap-3 text-center">
        <h2 className="text-2xl font-semibold text-text-05">
          {t("emptyTitle")}
        </h2>
        <p className="text-sm text-text-03">
          {hasAgents ? t("emptySubtitle") : t("emptyNoAgents")}
        </p>
      </div>
    </div>
  );
}

function NoAgentsHint() {
  const t = useTranslations("chat");
  return (
    <div className="flex flex-col items-center gap-3 rounded-(--radius-card) border border-dashed border-border-02 bg-background-tint p-6 text-center">
      <p className="text-sm text-text-05">{t("noAgentsTitle")}</p>
      <p className="text-xs text-text-03">{t("noAgentsBody")}</p>
      <Link href={ROUTES.adminAgents} className={buttonClassName()}>
        {t("noAgentsCta")}
      </Link>
    </div>
  );
}

function setsEqual<T>(a: Set<T>, b: Set<T>): boolean {
  if (a.size !== b.size) return false;
  for (const v of a) if (!b.has(v)) return false;
  return true;
}

async function syncRoster(
  threadId: string,
  agentIds: string[],
): Promise<boolean> {
  try {
    const result = await replaceThreadAgentsAction(threadId, agentIds);
    return Boolean(result && "ok" in result && result.ok);
  } catch (err) {
    console.warn("[chat] roster sync failed", err);
    return false;
  }
}
