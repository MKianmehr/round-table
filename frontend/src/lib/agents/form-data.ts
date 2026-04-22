import type { AgentCreate, StarterMessage } from "@/types/agent";
import type { AgentInput } from "@/lib/agents/schemas";

/**
 * Field names for the parallel `starter_messages` repeater rows. The same
 * names are referenced in the form component, the form-data parser, and
 * any future consumer — keep them here so all three move together.
 */
export const STARTER_MESSAGE_FIELDS = {
  name: "starter_message_name",
  message: "starter_message_message",
} as const;

export function pickString(formData: FormData, key: string): string {
  const raw = formData.get(key);
  return typeof raw === "string" ? raw : "";
}

export function pickStrings(formData: FormData, key: string): string[] {
  return formData
    .getAll(key)
    .filter((value): value is string => typeof value === "string");
}

export function pickBool(formData: FormData, key: string): boolean {
  return formData.has(key);
}

export function pickStarterMessages(formData: FormData): StarterMessage[] {
  const names = pickStrings(formData, STARTER_MESSAGE_FIELDS.name);
  const messages = pickStrings(formData, STARTER_MESSAGE_FIELDS.message);
  const length = Math.min(names.length, messages.length);
  const rows: StarterMessage[] = [];
  for (let i = 0; i < length; i += 1) {
    const name = names[i] ?? "";
    const message = messages[i] ?? "";
    // Drop rows the user added then left blank — treating them as
    // validation failures would surprise the user.
    if (name.trim() === "" && message.trim() === "") continue;
    rows.push({ name, message });
  }
  return rows;
}

export function toAgentPayload(input: AgentInput): AgentCreate {
  return {
    name: input.name,
    description: input.description ?? null,
    icon: input.icon ?? null,
    system_prompt: input.system_prompt,
    model_name: input.model_name,
    model_settings: input.model_settings,
    tools: input.tools,
    starter_messages: input.starter_messages,
    is_public: input.is_public,
    is_active: input.is_active,
    llm_credential_id: input.llm_credential_id,
  };
}

export interface RecoveredValues {
  name: string;
  description: string;
  icon: string;
  system_prompt: string;
  model_name: string;
  model_settings: string;
  llm_credential_id: string;
  tools: string[];
  starter_messages: StarterMessage[];
  is_public: boolean;
  is_active: boolean;
}

export function recoverFromFormData(formData: FormData): RecoveredValues {
  return {
    name: pickString(formData, "name"),
    description: pickString(formData, "description"),
    icon: pickString(formData, "icon"),
    system_prompt: pickString(formData, "system_prompt"),
    model_name: pickString(formData, "model_name"),
    model_settings: pickString(formData, "model_settings"),
    llm_credential_id: pickString(formData, "llm_credential_id"),
    tools: pickStrings(formData, "tools"),
    starter_messages: pickStarterMessages(formData),
    is_public: pickBool(formData, "is_public"),
    is_active: pickBool(formData, "is_active"),
  };
}
