import type { RecoveredValues } from "@/lib/agents/form-data";

export interface StarterMessage {
  name: string;
  message: string;
}

export interface Agent {
  id: string;
  name: string;
  description: string | null;
  icon: string | null;
  system_prompt: string;
  model_name: string;
  model_settings: Record<string, unknown>;
  tools: string[];
  starter_messages: StarterMessage[];
  is_public: boolean;
  is_active: boolean;
  llm_credential_id: string;
  user_id: string;
  created_at: string;
  updated_at: string;
}

export interface AgentCreate {
  name: string;
  description?: string | null;
  icon?: string | null;
  system_prompt: string;
  model_name: string;
  model_settings?: Record<string, unknown>;
  tools?: string[];
  starter_messages?: StarterMessage[];
  is_public?: boolean;
  is_active?: boolean;
  llm_credential_id: string;
}

export type AgentUpdate = Partial<AgentCreate>;

export interface AgentFormState {
  fieldErrors?: {
    name?: string[];
    description?: string[];
    icon?: string[];
    system_prompt?: string[];
    model_name?: string[];
    model_settings?: string[];
    tools?: string[];
    starter_messages?: string[];
    llm_credential_id?: string[];
  };
  error?: string;
  values?: RecoveredValues;
}
