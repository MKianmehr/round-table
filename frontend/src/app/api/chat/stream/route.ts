import type { NextRequest } from "next/server";

import {
  getAccessToken,
  getRefreshToken,
  setAuthCookies,
} from "@/lib/auth/cookies";
import { refreshTokens } from "@/lib/auth/refresh";
import { API_BASE_URL, API_V1 } from "@/lib/config";

/**
 * Streaming proxy for the backend round-table endpoint.
 *
 * The client fires a `POST /api/chat/stream` with the `useChat`-shaped body
 * plus `{ agent_ids, mode, max_rounds }`. We attach the bearer from the
 * httpOnly access cookie (browser JS can't read it) and pipe the upstream
 * SSE body straight through. If the upstream 401s before emitting bytes,
 * we try one refresh + retry; subsequent 401 bubbles to the client as 401
 * and the client redirects through `/auth/logout`.
 *
 * `request.signal` is forwarded to the upstream fetch so that the client
 * aborting (Stop button, navigation away) propagates to FastAPI's
 * `is_disconnected()` poller and the graph's `finally` persists partials.
 */

const SSE_HEADERS: HeadersInit = {
  "Content-Type": "text/event-stream; charset=utf-8",
  "Cache-Control": "no-cache, no-transform",
  Connection: "keep-alive",
  "X-Accel-Buffering": "no",
  "x-vercel-ai-ui-message-stream": "v1",
};

const UPSTREAM_PATH = `${API_BASE_URL}${API_V1}/chat`;

async function forward(
  body: string,
  signal: AbortSignal,
  accessToken: string | undefined,
): Promise<Response> {
  const headers = new Headers({
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  });
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  return fetch(UPSTREAM_PATH, {
    method: "POST",
    headers,
    body,
    cache: "no-store",
    redirect: "error",
    signal,
    // Node's undici requires this hint to actually stream the response body
    // instead of buffering the whole thing before returning.
    duplex: "half",
  } as RequestInit & { duplex: "half" });
}

export async function POST(request: NextRequest): Promise<Response> {
  const body = await request.text();

  let accessToken = await getAccessToken();
  let upstream: Response;

  try {
    upstream = await forward(body, request.signal, accessToken);
  } catch (err) {
    if (isAbort(err)) return new Response(null, { status: 499 });
    return jsonError(502, "upstream_unreachable");
  }

  if (upstream.status === 401) {
    await consumeSilently(upstream);
    const refresh = await getRefreshToken();
    if (refresh) {
      const tokens = await refreshTokens(refresh);
      if (tokens) {
        await setAuthCookies(tokens);
        accessToken = tokens.access_token;
        try {
          upstream = await forward(body, request.signal, accessToken);
        } catch (err) {
          if (isAbort(err)) return new Response(null, { status: 499 });
          return jsonError(502, "upstream_unreachable");
        }
      }
    }
  }

  if (!upstream.ok || !upstream.body) {
    const detail = await upstream.text().catch(() => "");
    return jsonError(upstream.status || 502, detail || "upstream_error");
  }

  return new Response(upstream.body, {
    status: 200,
    headers: SSE_HEADERS,
  });
}

function isAbort(err: unknown): boolean {
  return (
    err instanceof DOMException
      ? err.name === "AbortError"
      : err instanceof Error && err.name === "AbortError"
  );
}

async function consumeSilently(response: Response): Promise<void> {
  try {
    await response.body?.cancel();
  } catch {
    // Intentionally swallow — we're just freeing the socket.
  }
}

function jsonError(status: number, message: string): Response {
  return new Response(JSON.stringify({ error: message }), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
