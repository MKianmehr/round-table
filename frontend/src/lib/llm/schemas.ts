import * as z from "zod";

/**
 * Messages consumed by `buildLlmCredentialSchema`. Plain object (not a `t`
 * function) so the schema module stays framework-agnostic, mirroring
 * `buildLoginSchema` in `@/lib/auth/schemas`.
 */
export interface LlmCredentialSchemaMessages {
  nameRequired: string;
  providerRequired: string;
  apiKeyRequired: string;
}

/**
 * Create-form schema factory. Validates that required fields are non-empty.
 * Provider validity is enforced by the backend (`LLMProvider` StrEnum) —
 * the frontend keeps the type open so adding a provider is a backend-only
 * change.
 */
export function buildLlmCredentialSchema(messages: LlmCredentialSchemaMessages) {
  return z
    .object({
      name: z.string().trim().min(1, messages.nameRequired).max(100),
      description: z
        .string()
        .trim()
        .max(500)
        .optional()
        .transform((v) => (v ? v : undefined)),
      provider: z.string().trim().min(1, messages.providerRequired),
      api_key: z.string().min(1, messages.apiKeyRequired),
    })
    .strict();
}

export type LlmCredentialInput = z.infer<
  ReturnType<typeof buildLlmCredentialSchema>
>;
