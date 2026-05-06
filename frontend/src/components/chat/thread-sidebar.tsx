import { Settings } from "lucide-react";
import Link from "next/link";
import { getTranslations } from "next-intl/server";

import { NewChatButton } from "@/components/chat/new-chat-button";
import { ThreadList } from "@/components/chat/thread-list";
import { BrandLink } from "@/components/admin/brand-link";
import { deleteThreadAction } from "@/app/app/chat/actions";
import { listThreads } from "@/lib/api/chat";
import { ROUTES } from "@/lib/config";
import type { ChatThreadListItem } from "@/types/chat";

/** Server Component. Fetches threads and renders the sidebar contents
 *  (brand, "New chat" button, thread list, admin link). */
export async function ThreadSidebar() {
  const t = await getTranslations("chat.threadList");
  let threads: ChatThreadListItem[] = [];
  try {
    threads = await listThreads();
  } catch {
    // Empty-state falls through. A deeper error would be logged server-side
    // but we don't want to break the chat surface.
    threads = [];
  }

  return (
    <>
      <div className="flex h-14 items-center border-b border-border-01 px-4">
        <BrandLink />
      </div>

      <div className="flex flex-col gap-2 p-3">
        <NewChatButton />
      </div>

      <div className="flex flex-col gap-1 pb-2">
        <h2 className="px-4 pt-2 text-xs font-semibold uppercase tracking-wide text-text-01">
          {t("heading")}
        </h2>
        <div className="flex-1 overflow-y-auto">
          <ThreadList threads={threads} onDelete={deleteThreadAction} />
        </div>
      </div>

      <div className="mt-auto border-t border-border-01 p-3">
        <Link
          href={ROUTES.adminAgents}
          className="flex items-center gap-2 rounded-(--radius-control) px-3 py-2 text-sm text-text-03 transition hover:bg-background hover:text-text-05"
        >
          <Settings className="h-4 w-4" aria-hidden />
          <span>{t("manageAgents")}</span>
        </Link>
      </div>
    </>
  );
}
