import { ChatShell } from "@/components/chat/chat-shell";
import { ThreadSidebar } from "@/components/chat/thread-sidebar";

/**
 * The layout stays stable between `/app/chat` and `/app/chat/[threadId]`,
 * which means the `ChatConversation` mounted by either page isn't unmounted
 * when the URL flips during the first-send flow. That preserves streaming
 * state across the promote-to-named-URL transition.
 */
export default function ChatLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ChatShell sidebar={<ThreadSidebar />}>{children}</ChatShell>
  );
}
