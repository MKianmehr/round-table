"use server";

import { revalidatePath } from "next/cache";

import { ApiError } from "@/lib/api/client";
import { deleteThread, replaceThreadAgents } from "@/lib/api/chat";
import { requireSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";

export type DeleteThreadResult =
  | { error: "not_found" }
  | { error: "generic" }
  | undefined;

export async function deleteThreadAction(
  id: string,
): Promise<DeleteThreadResult> {
  await requireSession();
  try {
    await deleteThread(id);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return { error: "not_found" };
    }
    console.error("[chat] delete thread failed:", err);
    return { error: "generic" };
  }
  revalidatePath(ROUTES.chat);
  return undefined;
}

export type ReplaceAgentsResult =
  | { error: "not_found" }
  | { error: "generic" }
  | { ok: true };

export async function replaceThreadAgentsAction(
  threadId: string,
  agentIds: string[],
): Promise<ReplaceAgentsResult> {
  await requireSession();
  try {
    await replaceThreadAgents(threadId, agentIds);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return { error: "not_found" };
    }
    console.error("[chat] replace thread agents failed:", err);
    return { error: "generic" };
  }
  return { ok: true };
}
