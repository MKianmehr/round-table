"use server";

import { revalidatePath } from "next/cache";

import { ApiError } from "@/lib/api/client";
import { deleteLlmCredential } from "@/lib/api/llm-credentials";
import { requireSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";

export type DeleteLlmCredentialResult =
  | { error: "in_use" }
  | { error: "generic" }
  | undefined;

/**
 * Server Action called from `DeleteCredentialDialog`. Returns a small result
 * object so the client can localize the error without round-tripping the
 * translated string through the action boundary.
 *
 * A 409 from the backend signals `LLMCredentialInUseError` (an assistant
 * references the credential). Any other failure is surfaced as "generic".
 */
export async function deleteLlmCredentialAction(
  id: string,
): Promise<DeleteLlmCredentialResult> {
  await requireSession();
  try {
    await deleteLlmCredential(id);
  } catch (err) {
    if (err instanceof ApiError && err.status === 409) {
      return { error: "in_use" };
    }
    console.error("[admin/llm] delete failed:", err);
    return { error: "generic" };
  }
  revalidatePath(ROUTES.adminLlmCredentials);
  return undefined;
}
