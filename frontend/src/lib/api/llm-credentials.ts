import "server-only";

import { apiFetch } from "@/lib/api/client";
import type {
  LlmCredential,
  LlmCredentialCreate,
  LlmProviderDescriptor,
} from "@/types/llm";

/** GET /api/v1/llm-credentials/ — list the current user's credentials. */
export function listLlmCredentials(): Promise<LlmCredential[]> {
  return apiFetch<LlmCredential[]>("/llm-credentials/");
}

/** GET /api/v1/llm-credentials/providers — list the well-known provider catalog. */
export function listLlmProviders(): Promise<LlmProviderDescriptor[]> {
  return apiFetch<LlmProviderDescriptor[]>("/llm-credentials/providers");
}

/** POST /api/v1/llm-credentials/ — create a new credential for the current user. */
export function createLlmCredential(
  payload: LlmCredentialCreate,
): Promise<LlmCredential> {
  return apiFetch<LlmCredential>("/llm-credentials/", {
    method: "POST",
    body: payload,
  });
}

/** DELETE /api/v1/llm-credentials/{id} — returns 204 No Content. */
export function deleteLlmCredential(id: string): Promise<void> {
  return apiFetch<void>(`/llm-credentials/${id}`, { method: "DELETE" });
}
