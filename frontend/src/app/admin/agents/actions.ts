"use server";

import { revalidatePath } from "next/cache";

import { deleteAgent } from "@/lib/api/agents";
import { ApiError } from "@/lib/api/client";
import { requireSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";

export type DeleteAgentResult =
  | { error: "not_found" }
  | { error: "generic" }
  | undefined;

export async function deleteAgentAction(
  id: string,
): Promise<DeleteAgentResult> {
  await requireSession();
  try {
    await deleteAgent(id);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return { error: "not_found" };
    }
    console.error("[admin/agents] delete failed:", err);
    return { error: "generic" };
  }
  revalidatePath(ROUTES.adminAgents);
  return undefined;
}
