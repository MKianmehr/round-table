"use server";

import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";

import { ApiError } from "@/lib/api/client";
import { createLlmCredential } from "@/lib/api/llm-credentials";
import { requireSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";
import { buildLlmCredentialSchema } from "@/lib/llm/schemas";
import type { LlmCredentialFormState } from "@/types/llm";

type CreateT = Awaited<ReturnType<typeof getTranslations<"admin.llm">>>;

function pickString(formData: FormData, key: string): string {
  const raw = formData.get(key);
  return typeof raw === "string" ? raw : "";
}

function mapCreateError(err: unknown, t: CreateT): string {
  if (err instanceof ApiError) {
    if (err.status === 409) return t("errors.nameTaken");
    const detail =
      err.detail && typeof err.detail === "object" && "detail" in err.detail
        ? (err.detail as { detail: unknown }).detail
        : null;
    if (typeof detail === "string" && detail.trim().length > 0) return detail;
  }
  return t("errors.generic");
}

export async function createLlmCredentialAction(
  _previousState: LlmCredentialFormState,
  formData: FormData,
): Promise<LlmCredentialFormState> {
  await requireSession();
  const t = await getTranslations("admin.llm");

  const rawName = pickString(formData, "name");
  const rawDescription = pickString(formData, "description");
  const rawProvider = pickString(formData, "provider");
  const rawApiKey = pickString(formData, "api_key");

  const schema = buildLlmCredentialSchema({
    nameRequired: t("validation.nameRequired"),
    providerRequired: t("validation.providerRequired"),
    apiKeyRequired: t("validation.apiKeyRequired"),
  });

  const parsed = schema.safeParse({
    name: rawName,
    description: rawDescription || undefined,
    provider: rawProvider,
    api_key: rawApiKey,
  });

  if (!parsed.success) {
    return {
      fieldErrors: parsed.error.flatten().fieldErrors,
      values: {
        name: rawName || undefined,
        description: rawDescription || undefined,
        provider: rawProvider || undefined,
      },
    };
  }

  try {
    await createLlmCredential({
      name: parsed.data.name,
      description: parsed.data.description ?? null,
      provider: parsed.data.provider,
      api_key: parsed.data.api_key,
    });
  } catch (err) {
    return {
      error: mapCreateError(err, t),
      values: {
        name: parsed.data.name,
        description: parsed.data.description,
        provider: parsed.data.provider,
      },
    };
  }

  // `redirect` re-runs the destination Server Component fresh, so the
  // dashboard's fetch will see the newly-created credential.
  redirect(ROUTES.adminLlmCredentials);
}
