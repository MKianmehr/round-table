import "server-only";

import { getAccessToken } from "@/lib/auth/cookies";

/**
 * Lightweight session check used by Server Components and the `proxy.ts`
 * route guard. A valid access cookie is treated as "logged in"; the full user
 * object is fetched on-demand via `meRequest()` where needed.
 *
 * This does NOT verify the JWT signature — that's the backend's job on every
 * authenticated request. A stolen/expired token still gets rejected downstream.
 */
export async function hasSession(): Promise<boolean> {
  const accessToken = await getAccessToken();
  return Boolean(accessToken);
}
