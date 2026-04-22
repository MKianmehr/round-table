import { flattenError } from "zod";
import { getTranslations } from "next-intl/server";

import { ApiError } from "@/lib/api/client";
import {
  recoverFromFormData,
  toAgentPayload,
  type RecoveredValues,
} from "@/lib/agents/form-data";
import { buildAgentSchema } from "@/lib/agents/schemas";
import type { AgentCreate, AgentFormState } from "@/types/agent";

type AgentsT = Awaited<ReturnType<typeof getTranslations<"admin.agents">>>;

export type ParseResult =
  | { ok: true; payload: AgentCreate; recovered: RecoveredValues }
  | { ok: false; state: AgentFormState };

/**
 * Shared validate-and-recover flow used by both the create and edit
 * actions. Returns a ready-to-send payload on success, or an
 * `AgentFormState` with populated `fieldErrors` + `values` on failure.
 */
export function parseAgentSubmission(
  formData: FormData,
  t: AgentsT,
): ParseResult {
  const recovered = recoverFromFormData(formData);

  const schema = buildAgentSchema({
    nameRequired: t("validation.nameRequired"),
    systemPromptRequired: t("validation.systemPromptRequired"),
    modelNameRequired: t("validation.modelNameRequired"),
    credentialRequired: t("validation.credentialRequired"),
    modelSettingsInvalid: t("validation.modelSettingsInvalid"),
    starterMessageNameRequired: t("validation.starterMessageNameRequired"),
    starterMessageMessageRequired: t(
      "validation.starterMessageMessageRequired",
    ),
  });

  const parsed = schema.safeParse({
    name: recovered.name,
    description: recovered.description || undefined,
    icon: recovered.icon || undefined,
    system_prompt: recovered.system_prompt,
    model_name: recovered.model_name,
    model_settings: recovered.model_settings,
    tools: recovered.tools,
    starter_messages: recovered.starter_messages,
    is_public: recovered.is_public,
    is_active: recovered.is_active,
    llm_credential_id: recovered.llm_credential_id,
  });

  if (!parsed.success) {
    return {
      ok: false,
      state: {
        fieldErrors: flattenError(parsed.error).fieldErrors,
        values: recovered,
      },
    };
  }

  return { ok: true, payload: toAgentPayload(parsed.data), recovered };
}

/** Shared 409/credential-404 mapping. Callers add their own fallbacks
 *  for the routes where a 404 means "agent missing" (edit path). */
export function mapCommonApiError(err: unknown, t: AgentsT): string | null {
  if (!(err instanceof ApiError)) return null;
  if (err.status === 409) return t("errors.nameTaken");
  if (err.status === 404) {
    const detail =
      err.detail && typeof err.detail === "object" && "detail" in err.detail
        ? String((err.detail as { detail: unknown }).detail ?? "")
        : "";
    if (/credential/i.test(detail)) return t("errors.invalidCredential");
  }
  return null;
}
