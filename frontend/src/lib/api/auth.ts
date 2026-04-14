import "server-only";

import { apiFetch } from "@/lib/api/client";
import type { LoginPayload, TokenResponse, User } from "@/types/auth";

/** POST /api/v1/auth/login — exchanges credentials for a JWT pair. */
export function loginRequest(payload: LoginPayload): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/auth/login", {
    method: "POST",
    body: payload,
    skipAuth: true,
  });
}

/** POST /api/v1/auth/refresh — issues a fresh access + refresh token pair. */
export function refreshRequest(refreshToken: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/auth/refresh", {
    method: "POST",
    body: { refresh_token: refreshToken },
    skipAuth: true,
  });
}

/**
 * GET /api/v1/users/me — returns the authenticated user profile.
 * Backend endpoint TBD; the function is shaped so the UI can adopt it later.
 */
export function meRequest(): Promise<User> {
  return apiFetch<User>("/users/me");
}
