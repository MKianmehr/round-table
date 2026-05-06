/**
 * Runtime configuration for the frontend.
 *
 * Values read from `process.env` are only resolved on the server (Server
 * Components, Server Actions, `proxy.ts`). `NEXT_PUBLIC_*` values are the only
 * ones inlined into the client bundle — everything here is server-only unless
 * explicitly re-exported for the client.
 */

/**
 * Base URL for the FastAPI backend.
 * Prefers `INTERNAL_API_URL` (e.g. `http://backend:8000` inside docker),
 * falls back to `NEXT_PUBLIC_API_URL` for local dev, then a hard default.
 */
export const API_BASE_URL: string =
  process.env.INTERNAL_API_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

/** All backend v1 endpoints live under this prefix. */
export const API_V1 = "/api/v1";

/** Cookie names for the session tokens. */
export const ACCESS_COOKIE = "rt_access";
export const REFRESH_COOKIE = "rt_refresh";

/**
 * Cookie lifetimes in seconds. Should mirror the backend's JWT TTLs
 * (`AUTH_ACCESS_TOKEN_EXPIRE_MINUTES` / `AUTH_REFRESH_TOKEN_EXPIRE_DAYS`)
 * with a small negative skew on access: the browser should drop the
 * cookie a bit before the backend rejects the token, so the proxy's
 * "access missing + refresh present → refresh here" path fires cleanly
 * instead of apiFetch seeing a 401 with a present-but-expired cookie.
 */
export const ACCESS_COOKIE_MAX_AGE = 30 * 60 - 60; // 29 minutes (backend TTL is 30)
export const REFRESH_COOKIE_MAX_AGE = 7 * 24 * 60 * 60; // 7 days

/** Route paths. */
export const ROUTES = {
  login: "/auth/login",
  logout: "/auth/logout",
  home: "/",
  admin: "/admin",
  adminLlmCredentials: "/admin/configuration/llm",
  createLlmCredential: "/app/llm-credentials/create",
  adminAgents: "/admin/agents",
  createAgent: "/app/agents/create",
  editAgent: (id: string) => `/app/agents/${id}/edit`,
  chat: "/app/chat",
  chatThread: (id: string) => `/app/chat/${id}`,
} as const;
