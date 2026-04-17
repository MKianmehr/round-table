import { API_BASE_URL, API_V1 } from "@/lib/config";
import type { TokenResponse } from "@/types/auth";

const REFRESH_TIMEOUT_MS = 5_000;

/**
 * Per-session refresh coalescing. Keyed by refresh-token value (not a
 * module-global singleton) so two users on the same Node.js process can't
 * leak each other's rotated tokens. The backend rotates the refresh token
 * on every call, so parallel refreshes with the same token revoke each
 * other — coalescing prevents that race for concurrent same-user requests.
 */
const inFlightRefreshes = new Map<string, Promise<TokenResponse | null>>();

/** Hit `/auth/refresh`. Safe from any server context — does not touch
 *  `next/headers` cookies. Returns `null` on any failure. */
export function refreshTokens(
  refreshToken: string,
): Promise<TokenResponse | null> {
  const existing = inFlightRefreshes.get(refreshToken);
  if (existing) return existing;

  const promise = doRefresh(refreshToken).finally(() => {
    inFlightRefreshes.delete(refreshToken);
  });
  inFlightRefreshes.set(refreshToken, promise);
  return promise;
}

async function doRefresh(
  refreshToken: string,
): Promise<TokenResponse | null> {
  try {
    const response = await fetch(`${API_BASE_URL}${API_V1}/auth/refresh`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store",
      signal: AbortSignal.timeout(REFRESH_TIMEOUT_MS),
    });
    if (!response.ok) {
      console.warn(`[auth] refresh rejected: ${response.status}`);
      return null;
    }
    return (await response.json()) as TokenResponse;
  } catch (err) {
    console.warn("[auth] refresh failed:", err);
    return null;
  }
}
