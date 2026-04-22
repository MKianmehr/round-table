"use server";

import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";

import { createAgent } from "@/lib/api/agents";
import { requireSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";
import {
  mapCommonApiError,
  parseAgentSubmission,
} from "@/lib/agents/submission";
import type { AgentFormState } from "@/types/agent";

export async function createAgentAction(
  _previous: AgentFormState,
  formData: FormData,
): Promise<AgentFormState> {
  await requireSession();
  const t = await getTranslations("admin.agents");

  const result = parseAgentSubmission(formData, t);
  if (!result.ok) return result.state;

  try {
    await createAgent(result.payload);
  } catch (err) {
    const message = mapCommonApiError(err, t);
    if (!message) console.error("[app/agents/create] failed:", err);
    return {
      error: message ?? t("errors.generic"),
      values: result.recovered,
    };
  }

  redirect(ROUTES.adminAgents);
}
