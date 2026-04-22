import "server-only";

import { redirect } from "next/navigation";

import {
  getAccessToken,
  getRefreshToken,
  setAuthCookies,
} from "@/lib/auth/cookies";
import { refreshTokens } from "@/lib/auth/refresh";
import { API_BASE_URL, API_V1, ROUTES } from "@/lib/config";

/**
 * Server-only fetch wrapper: attaches the bearer, refreshes on 401 with
 * one retry, disables Next.js fetch caching (auth responses are per-user).
 *
 * 204 returns `undefined` (`apiFetch<void>` at the call site). Any other
 * 2xx with an empty body throws — accidents shouldn't cascade into
 * "cannot read property of null" deep in the UI.
 */

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(status: number, detail: unknown, message?: string) {
    super(message ?? `API error ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export interface ApiFetchOptions extends Omit<RequestInit, "body"> {
  /** Serialized automatically as JSON. */
  body?: unknown;
  /** Skip attaching the access-token bearer (e.g. for `/auth/login` itself). */
  skipAuth?: boolean;
}

// Sentinel distinguishing "no body was sent" from a valid `null` JSON value.
const EMPTY_BODY = Symbol("empty-body");
type ParsedBody = unknown | typeof EMPTY_BODY;

function buildRequest(
  path: string,
  options: ApiFetchOptions,
  accessToken?: string,
): Request {
  const url = path.startsWith("http")
    ? path
    : `${API_BASE_URL}${API_V1}${path}`;

  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");

  let body: BodyInit | undefined;
  if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(options.body);
  }

  if (!options.skipAuth && accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  return new Request(url, {
    method: options.method ?? "GET",
    headers,
    body,
    cache: "no-store",
    // FastAPI auth never redirects — any 3xx here is a misconfiguration.
    redirect: "error",
  });
}

async function parseBody(response: Response): Promise<ParsedBody> {
  const text = await response.text();
  if (text.length === 0) return EMPTY_BODY;
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    return JSON.parse(text);
  }
  return text;
}

async function refreshAndPersist(
  refreshToken: string,
): Promise<string | null> {
  const tokens = await refreshTokens(refreshToken);
  if (!tokens) return null;
  // No-op in a Server Component render; persists in Server Actions.
  await setAuthCookies(tokens);
  return tokens.access_token;
}

export async function apiFetch<T = unknown>(
  path: string,
  options: ApiFetchOptions = {},
): Promise<T> {
  const accessToken = options.skipAuth ? undefined : await getAccessToken();
  let response = await fetch(buildRequest(path, options, accessToken));

  if (response.status === 401 && !options.skipAuth) {
    const refreshToken = await getRefreshToken();
    const nextAccess = refreshToken
      ? await refreshAndPersist(refreshToken)
      : null;
    if (nextAccess) {
      response = await fetch(buildRequest(path, options, nextAccess));
    }
    // Any remaining 401 means we can't recover: refresh missing, refresh
    // rejected, or the retry still 401'd (stale claims, revoked user, etc.).
    // Bounce via /auth/logout — a Route Handler is the only server context
    // that can both mutate cookies AND redirect, so going directly to
    // /auth/login would leave the stale cookies in the browser and the
    // login page's `hasSession()` check would bounce the user right back.
    if (response.status === 401) {
      redirect(ROUTES.logout);
    }
  }

  if (!response.ok) {
    const detail = await parseBody(response).catch(() => null);
    throw new ApiError(
      response.status,
      detail === EMPTY_BODY ? null : detail,
    );
  }

  if (response.status === 204) return undefined as T;

  const parsed = await parseBody(response);
  if (parsed === EMPTY_BODY) {
    throw new ApiError(
      response.status,
      null,
      `API returned an empty body for ${path}`,
    );
  }
  return parsed as T;
}
