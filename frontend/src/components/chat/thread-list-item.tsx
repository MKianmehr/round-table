"use client";

import { Trash2 } from "lucide-react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { useState, useTransition } from "react";

import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { IconButton } from "@/components/ui/icon-button";
import { ROUTES } from "@/lib/config";
import { cn } from "@/lib/utils/cn";
import type { ChatThreadListItem } from "@/types/chat";

interface ThreadListItemProps {
  thread: ChatThreadListItem;
  active: boolean;
  onDelete: (id: string) => Promise<{ error?: string } | void>;
}

export function ThreadListItem({ thread, active, onDelete }: ThreadListItemProps) {
  const t = useTranslations("chat.threadList");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  const confirm = () => {
    startTransition(async () => {
      const result = await onDelete(thread.id);
      if (result && "error" in result && result.error) {
        setError(result.error);
      } else {
        setError(null);
        setConfirmOpen(false);
      }
    });
  };

  return (
    <>
      <div
        className={cn(
          "group relative flex items-center rounded-(--radius-control) transition",
          active
            ? "bg-accent text-accent-foreground"
            : "text-text-03 hover:bg-background hover:text-text-05",
        )}
      >
        <Link
          href={ROUTES.chatThread(thread.id)}
          aria-current={active ? "page" : undefined}
          className="flex min-w-0 flex-1 items-center px-3 py-2 text-sm"
        >
          <span className="truncate">{thread.title || t("untitled")}</span>
        </Link>
        <IconButton
          aria-label={`${t("deleteLabel")} ${thread.title}`}
          icon={Trash2}
          variant="ghost"
          size="sm"
          onClick={() => setConfirmOpen(true)}
          className={cn(
            "mr-1 opacity-0 transition group-hover:opacity-100 focus-within:opacity-100",
            active && "text-accent-foreground hover:bg-accent-hover",
          )}
        />
      </div>

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={(open) => {
          setConfirmOpen(open);
          if (!open) setError(null);
        }}
        title={t("deleteConfirmTitle")}
        body={t("deleteConfirmBody", { name: thread.title })}
        confirmLabel={t("deleteConfirmSubmit")}
        cancelLabel={t("deleteConfirmCancel")}
        variant="danger"
        onConfirm={confirm}
        error={error}
        pending={pending}
      />
    </>
  );
}
