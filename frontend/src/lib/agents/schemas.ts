import * as z from "zod";

export interface AgentSchemaMessages {
  nameRequired: string;
  systemPromptRequired: string;
  modelNameRequired: string;
  credentialRequired: string;
  modelSettingsInvalid: string;
  starterMessageNameRequired: string;
  starterMessageMessageRequired: string;
}

// `model_settings` comes off the form as a user-typed JSON string — parse
// here so the action never has to. Empty → `{}` (backend accepts it).
export function buildAgentSchema(messages: AgentSchemaMessages) {
  const starterMessage = z.object({
    name: z.string().trim().min(1, messages.starterMessageNameRequired).max(100),
    message: z
      .string()
      .trim()
      .min(1, messages.starterMessageMessageRequired)
      .max(2000),
  });

  const modelSettings = z
    .string()
    .optional()
    .transform((raw, ctx): Record<string, unknown> => {
      const trimmed = raw?.trim();
      if (!trimmed) return {};
      try {
        const parsed = JSON.parse(trimmed);
        if (
          parsed === null ||
          typeof parsed !== "object" ||
          Array.isArray(parsed)
        ) {
          ctx.addIssue({
            code: "custom",
            message: messages.modelSettingsInvalid,
          });
          return z.NEVER;
        }
        return parsed as Record<string, unknown>;
      } catch {
        ctx.addIssue({
          code: "custom",
          message: messages.modelSettingsInvalid,
        });
        return z.NEVER;
      }
    });

  return z
    .object({
      name: z.string().trim().min(1, messages.nameRequired).max(100),
      description: z
        .string()
        .trim()
        .max(500)
        .optional()
        .transform((v) => (v ? v : undefined)),
      icon: z
        .string()
        .trim()
        .max(50)
        .optional()
        .transform((v) => (v ? v : undefined)),
      system_prompt: z.string().trim().min(1, messages.systemPromptRequired),
      model_name: z
        .string()
        .trim()
        .min(1, messages.modelNameRequired)
        .max(100),
      model_settings: modelSettings,
      tools: z.array(z.string().trim().min(1)).default([]),
      starter_messages: z.array(starterMessage).default([]),
      is_public: z.boolean().default(false),
      is_active: z.boolean().default(true),
      llm_credential_id: z
        .string()
        .trim()
        .min(1, messages.credentialRequired),
    })
    .strict();
}

export type AgentInput = z.infer<ReturnType<typeof buildAgentSchema>>;
