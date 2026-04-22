import "server-only";

import { apiFetch } from "@/lib/api/client";
import type { Agent, AgentCreate, AgentUpdate } from "@/types/agent";

export function listAgents(): Promise<Agent[]> {
  return apiFetch<Agent[]>("/agents/");
}

export function getAgent(id: string): Promise<Agent> {
  return apiFetch<Agent>(`/agents/${id}`);
}

export function createAgent(payload: AgentCreate): Promise<Agent> {
  return apiFetch<Agent>("/agents/", {
    method: "POST",
    body: payload,
  });
}

export function updateAgent(id: string, payload: AgentUpdate): Promise<Agent> {
  return apiFetch<Agent>(`/agents/${id}`, {
    method: "PATCH",
    body: payload,
  });
}

export function deleteAgent(id: string): Promise<void> {
  return apiFetch<void>(`/agents/${id}`, { method: "DELETE" });
}
