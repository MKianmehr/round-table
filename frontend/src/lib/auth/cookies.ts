import "server-only";

import { cookies } from "next/headers";
import type { RequestCookies } from "next/dist/server/web/spec-extension/cookies";

import {
  ACCESS_COOKIE,
  ACCESS_COOKIE_MAX_AGE,
  REFRESH_COOKIE,
  REFRESH_COOKIE_MAX_AGE,
} from "@/lib/config";
import type { TokenResponse } from "@/types/auth";

export const BASE_COOKIE_OPTIONS = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: process.env.NODE_ENV === "production",
  path: "/",
};

// Next throws plain `Error` with these substrings when cookies().set/.delete
// runs in a Server Component render — no exported class to `instanceof`.
function isReadOnlyCookieError(err: unknown): boolean {
  if (!(err instanceof Error)) return false;
  return (
    err.message.includes("Cookies can only be modified") ||
    err.message.includes("ReadonlyRequestCookies")
  );
}

export async function setAuthCookies(tokens: TokenResponse): Promise<void> {
  const store = await cookies();
  try {
    store.set(ACCESS_COOKIE, tokens.access_token, {
      ...BASE_COOKIE_OPTIONS,
      maxAge: ACCESS_COOKIE_MAX_AGE,
    });
    store.set(REFRESH_COOKIE, tokens.refresh_token, {
      ...BASE_COOKIE_OPTIONS,
      maxAge: REFRESH_COOKIE_MAX_AGE,
    });
  } catch (err) {
    if (isReadOnlyCookieError(err)) {
      console.warn("[auth] skipped cookie write (read-only context)");
      return;
    }
    throw err;
  }
}

export async function clearAuthCookies(): Promise<void> {
  const store = await cookies();
  try {
    store.delete(ACCESS_COOKIE);
    store.delete(REFRESH_COOKIE);
  } catch (err) {
    if (isReadOnlyCookieError(err)) {
      console.warn("[auth] skipped cookie clear (read-only context)");
      return;
    }
    throw err;
  }
}

export async function getAccessToken(): Promise<string | undefined> {
  const store = await cookies();
  return store.get(ACCESS_COOKIE)?.value;
}

export async function getRefreshToken(): Promise<string | undefined> {
  const store = await cookies();
  return store.get(REFRESH_COOKIE)?.value;
}

/** Rebuild a request's `Cookie` header with the given name→value overrides
 *  merged in. Used by the proxy when it refreshes tokens mid-request and
 *  needs downstream Server Components to see the fresh values. */
export function mergeCookieHeader(
  incoming: RequestCookies,
  overrides: Record<string, string>,
): string {
  const merged = new Map<string, string>();
  for (const { name, value } of incoming.getAll()) {
    merged.set(name, value);
  }
  for (const [name, value] of Object.entries(overrides)) {
    merged.set(name, value);
  }
  return Array.from(merged, ([name, value]) => `${name}=${value}`).join("; ");
}
