import "server-only";

import { apiFetch } from "@/lib/api/client";
import type { Agent } from "@/types/agent";
import type {
  ChatMessage,
  ChatThread,
  ChatThreadDetail,
  ChatThreadListItem,
} from "@/types/chat";

export function listThreads(): Promise<ChatThreadListItem[]> {
  return apiFetch<ChatThreadListItem[]>("/chat/threads");
}

export function getThread(id: string): Promise<ChatThreadDetail> {
  return apiFetch<ChatThreadDetail>(`/chat/threads/${id}`);
}

export function createThread(payload: {
  title: string;
  agent_ids: string[];
}): Promise<ChatThread> {
  return apiFetch<ChatThread>("/chat/threads", {
    method: "POST",
    body: payload,
  });
}

export function deleteThread(id: string): Promise<void> {
  return apiFetch<void>(`/chat/threads/${id}`, { method: "DELETE" });
}

export function listThreadMessages(id: string): Promise<ChatMessage[]> {
  return apiFetch<ChatMessage[]>(`/chat/threads/${id}/messages`);
}

export function listThreadAgents(id: string): Promise<Agent[]> {
  return apiFetch<Agent[]>(`/chat/threads/${id}/agents`);
}

export function replaceThreadAgents(
  id: string,
  agentIds: string[],
): Promise<Agent[]> {
  return apiFetch<Agent[]>(`/chat/threads/${id}/agents`, {
    method: "PUT",
    body: { agent_ids: agentIds },
  });
}
