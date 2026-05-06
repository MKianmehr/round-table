import { ChatConversation } from "@/components/chat/chat-conversation";
import { listAgents } from "@/lib/api/agents";
import type { Agent } from "@/types/agent";

export default async function ChatIndexPage() {
  let agents: Agent[] = [];
  try {
    agents = await listAgents();
  } catch {
    agents = [];
  }

  return <ChatConversation threadId={null} agents={agents} />;
}
