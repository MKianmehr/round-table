import type { Agent } from "@/types/agent";

export type MessageRole = "user" | "assistant" | "system" | "tool";

/** Row-shape returned by the backend. `content` is JSON — for assistant
 *  turns it carries `{ text, thinking? }`; for user turns, `{ text }`. */
export interface ChatMessage {
  id: string;
  thread_id: string;
  role: MessageRole;
  content: { text?: string; thinking?: string } & Record<string, unknown>;
  sender_name: string | null;
  user_id: string | null;
  agent_id: string | null;
  error: string | null;
  token_count: number | null;
  created_at: string;
}

export interface ChatThread {
  id: string;
  title: string;
  user_id: string;
  created_at: string;
  updated_at: string;
}

export interface ChatThreadListItem {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatThreadDetail extends ChatThread {
  messages: ChatMessage[];
  agents: Agent[];
}

/** Compact identity the UI needs to render an agent bubble header. */
export interface UiAgent {
  id: string;
  name: string;
  icon: string | null;
}

export interface UiUserMessage {
  id: string;
  role: "user";
  text: string;
  createdAt: string;
}

export interface UiAgentMessage {
  id: string;
  role: "assistant";
  agent: UiAgent;
  text: string;
  thinking?: string;
  streaming: boolean;
  error?: string | null;
  createdAt: string;
}

export type UiMessage = UiUserMessage | UiAgentMessage;
