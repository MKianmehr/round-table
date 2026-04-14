import "server-only";

import { cookies } from "next/headers";

import {
  ACCESS_COOKIE,
  ACCESS_COOKIE_MAX_AGE,
  REFRESH_COOKIE,
  REFRESH_COOKIE_MAX_AGE,
} from "@/lib/config";
import type { TokenResponse } from "@/types/auth";

/**
 * Cookie-based session helpers.
 *
 * Both cookies are `httpOnly` — the client JS bundle never sees the raw JWT.
 * `SameSite=Lax` is sufficient for form posts to the same origin; the Server
 * Action is what talks to the backend, so the token never leaves the server.
 */

type CookieOptions = Parameters<
  Awaited<ReturnType<typeof cookies>>["set"]
>[2];

const baseOptions: CookieOptions = {
  httpOnly: true,
  sameSite: "lax",
  secure: process.env.NODE_ENV === "production",
  path: "/",
};

export async function setAuthCookies(tokens: TokenResponse): Promise<void> {
  const store = await cookies();
  store.set(ACCESS_COOKIE, tokens.access_token, {
    ...baseOptions,
    maxAge: ACCESS_COOKIE_MAX_AGE,
  });
  store.set(REFRESH_COOKIE, tokens.refresh_token, {
    ...baseOptions,
    maxAge: REFRESH_COOKIE_MAX_AGE,
  });
}

export async function clearAuthCookies(): Promise<void> {
  const store = await cookies();
  store.delete(ACCESS_COOKIE);
  store.delete(REFRESH_COOKIE);
}

export async function getAccessToken(): Promise<string | undefined> {
  const store = await cookies();
  return store.get(ACCESS_COOKIE)?.value;
}

export async function getRefreshToken(): Promise<string | undefined> {
  const store = await cookies();
  return store.get(REFRESH_COOKIE)?.value;
}
