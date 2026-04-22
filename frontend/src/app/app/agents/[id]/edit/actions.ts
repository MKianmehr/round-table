"use server";

import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";

import { updateAgent } from "@/lib/api/agents";
import { ApiError } from "@/lib/api/client";
import { requireSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";
import {
  mapCommonApiError,
  parseAgentSubmission,
} from "@/lib/agents/submission";
import type { AgentFormState } from "@/types/agent";

export async function updateAgentAction(
  id: string,
  _previous: AgentFormState,
  formData: FormData,
): Promise<AgentFormState> {
  await requireSession();
  const t = await getTranslations("admin.agents");

  const result = parseAgentSubmission(formData, t);
  if (!result.ok) return result.state;

  try {
    await updateAgent(id, result.payload);
  } catch (err) {
    let message = mapCommonApiError(err, t);
    if (!message && err instanceof ApiError && err.status === 404) {
      message = t("errors.notFound");
    }
    if (!message) console.error("[app/agents/edit] failed:", err);
    return {
      error: message ?? t("errors.generic"),
      values: result.recovered,
    };
  }

  redirect(ROUTES.adminAgents);
}
