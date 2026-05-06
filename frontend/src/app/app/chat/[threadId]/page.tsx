import { notFound } from "next/navigation";

import { ChatConversation } from "@/components/chat/chat-conversation";
import { ApiError } from "@/lib/api/client";
import { listAgents } from "@/lib/api/agents";
import { getThread } from "@/lib/api/chat";
import type { Agent } from "@/types/agent";
import type { ChatMessage, ChatThreadDetail, UiMessage } from "@/types/chat";

interface ChatThreadPageProps {
  params: Promise<{ threadId: string }>;
}

export default async function ChatThreadPage({ params }: ChatThreadPageProps) {
  const { threadId } = await params;

  let thread: ChatThreadDetail;
  try {
    thread = await getThread(threadId);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  let agents: Agent[] = thread.agents ?? [];
  if (agents.length === 0) {
    try {
      agents = await listAgents();
    } catch {
      agents = [];
    }
  }

  const initialMessages = hydrateMessages(thread.messages, thread.agents);
  const initialSelectedAgentIds = (thread.agents ?? []).map((a) => a.id);

  return (
    <ChatConversation
      threadId={threadId}
      agents={agents}
      initialMessages={initialMessages}
      initialSelectedAgentIds={initialSelectedAgentIds}
    />
  );
}

function hydrateMessages(
  messages: ChatMessage[],
  agents: Agent[],
): UiMessage[] {
  const agentsById = new Map(agents.map((a) => [a.id, a]));
  const result: UiMessage[] = [];
  for (const m of messages ?? []) {
    const text = typeof m.content?.text === "string" ? m.content.text : "";
    if (m.role === "user") {
      result.push({
        id: m.id,
        role: "user",
        text,
        createdAt: m.created_at,
      });
    } else if (m.role === "assistant" && m.agent_id) {
      const meta = agentsById.get(m.agent_id);
      result.push({
        id: m.id,
        role: "assistant",
        agent: {
          id: m.agent_id,
          name: m.sender_name || meta?.name || "Agent",
          icon: meta?.icon ?? null,
        },
        text,
        streaming: false,
        error: m.error,
        createdAt: m.created_at,
      });
    }
  }
  return result;
}
