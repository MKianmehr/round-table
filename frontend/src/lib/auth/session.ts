import "server-only";

import { redirect } from "next/navigation";

import { getAccessToken, getRefreshToken } from "@/lib/auth/cookies";
import { ROUTES } from "@/lib/config";

/**
 * Lightweight session check. A valid access cookie — or a refresh cookie
 * the proxy can still use — is treated as "logged in." Does NOT verify the
 * JWT signature; the backend rejects invalid/revoked tokens on every call.
 */
export async function hasSession(): Promise<boolean> {
  const [access, refresh] = await Promise.all([
    getAccessToken(),
    getRefreshToken(),
  ]);
  return Boolean(access || refresh);
}

/**
 * Defense-in-depth guard for Server Actions. Next.js's own docs recommend
 * verifying auth inside each Server Function rather than relying on the
 * proxy alone — a matcher change or moved action can silently slip past
 * proxy coverage. Calling this at the top of an action bounces the user
 * to login if neither session cookie is present.
 */
export async function requireSession(): Promise<void> {
  if (!(await hasSession())) {
    redirect(ROUTES.login);
  }
}
