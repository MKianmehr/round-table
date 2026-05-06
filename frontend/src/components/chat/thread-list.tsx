"use client";

import { useTranslations } from "next-intl";
import { useParams } from "next/navigation";

import { ThreadListItem } from "@/components/chat/thread-list-item";
import type { ChatThreadListItem } from "@/types/chat";

interface ThreadListProps {
  threads: ChatThreadListItem[];
  onDelete: (id: string) => Promise<{ error?: string } | void>;
}

export function ThreadList({ threads, onDelete }: ThreadListProps) {
  const t = useTranslations("chat.threadList");
  const params = useParams<{ threadId?: string | string[] }>();
  const active = Array.isArray(params.threadId)
    ? params.threadId[0]
    : params.threadId;

  if (threads.length === 0) {
    return (
      <p className="px-3 py-2 text-xs text-text-03">{t("empty")}</p>
    );
  }

  return (
    <ul className="flex flex-col gap-0.5 px-1.5">
      {threads.map((thread) => (
        <li key={thread.id}>
          <ThreadListItem
            thread={thread}
            active={thread.id === active}
            onDelete={onDelete}
          />
        </li>
      ))}
    </ul>
  );
}
