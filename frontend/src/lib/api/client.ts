import "server-only";

import {
  clearAuthCookies,
  getAccessToken,
  getRefreshToken,
  setAuthCookies,
} from "@/lib/auth/cookies";
import { API_BASE_URL, API_V1 } from "@/lib/config";
import type { TokenResponse } from "@/types/auth";

/**
 * Server-side HTTP client for the FastAPI backend.
 *
 * Responsibilities:
 * - Prepend `API_BASE_URL` + `/api/v1` to every path.
 * - Attach `Authorization: Bearer <access_token>` from the request cookie jar.
 * - On 401, coalesce concurrent refreshes into a single in-flight request,
 *   then retry the original call once. On refresh failure, clear cookies.
 * - Disable Next.js fetch caching (auth responses are user-specific).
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

async function buildRequest(
  path: string,
  options: ApiFetchOptions,
): Promise<Request> {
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

  if (!options.skipAuth) {
    const accessToken = await getAccessToken();
    if (accessToken) {
      headers.set("Authorization", `Bearer ${accessToken}`);
    }
  }

  return new Request(url, {
    method: options.method ?? "GET",
    headers,
    body,
    cache: "no-store",
    // Surface unexpected 3xx loudly — FastAPI auth doesn't redirect, so a
    // redirect here is a misconfiguration we want to see, not silently swallow.
    redirect: "error",
  });
}

async function parseBody(response: Response): Promise<unknown> {
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    // Let JSON errors surface — silently returning null would mask real issues.
    return response.json();
  }
  const text = await response.text();
  return text.length === 0 ? null : text;
}

/**
 * Coalesce concurrent refreshes into a single in-flight request. The backend
 * rotates the refresh token on every call (see
 * `backend/src/auth/repository.py`), so N parallel refreshes would revoke
 * each other and log the user out mid-session.
 */
let inFlightRefresh: Promise<boolean> | null = null;

async function performRefresh(): Promise<boolean> {
  const refreshToken = await getRefreshToken();
  if (!refreshToken) return false;

  try {
    const tokens = await apiFetch<TokenResponse>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
      skipAuth: true,
    });
    await setAuthCookies(tokens);
    return true;
  } catch (err) {
    // Expected auth failure (invalid / revoked / expired refresh token) →
    // tell the caller "session is over" so they can clear cookies cleanly.
    if (err instanceof ApiError) {
      console.warn(
        `[api] token refresh failed: status=${err.status}`,
        err.detail,
      );
      return false;
    }
    // Unknown failure (network, TLS, runtime bug) — don't silently log the
    // user out. Surface it so the caller can retry or show a real error.
    console.error("[api] token refresh errored:", err);
    throw err;
  }
}

function refreshSession(): Promise<boolean> {
  if (inFlightRefresh) return inFlightRefresh;
  inFlightRefresh = performRefresh().finally(() => {
    inFlightRefresh = null;
  });
  return inFlightRefresh;
}

export async function apiFetch<T = unknown>(
  path: string,
  options: ApiFetchOptions = {},
): Promise<T> {
  let response = await fetch(await buildRequest(path, options));

  // Token expired? Refresh (coalesced) and retry once.
  if (response.status === 401 && !options.skipAuth) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await fetch(await buildRequest(path, options));
    } else {
      // Refresh failed — clear stale cookies so the next request redirects cleanly.
      await clearAuthCookies();
    }
  }

  if (!response.ok) {
    const detail = await parseBody(response).catch(() => null);
    throw new ApiError(response.status, detail);
  }

  const parsed = await parseBody(response);
  if (parsed === null) {
    // All current callers (login/refresh/me) expect a body — an empty 2xx is
    // a contract violation, not success. Surface it rather than cast `null as T`.
    throw new ApiError(
      response.status,
      null,
      `API returned an empty body for ${path}`,
    );
  }
  return parsed as T;
}
