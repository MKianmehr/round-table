import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

import { ACCESS_COOKIE, REFRESH_COOKIE, ROUTES } from "@/lib/config";

/**
 * Cookie-clearing redirect. Exists because Server Component renders can't
 * mutate cookies — when `apiFetch` detects a dead session mid-render it
 * sends the browser here so this Route Handler can actually emit the
 * Set-Cookie-delete headers before bouncing to login.
 *
 * Location is emitted as a relative path (per RFC 7231 §7.1.2) so the
 * browser resolves it against the request URL. Building an absolute URL
 * via `request.nextUrl` breaks under Docker port-forwarding because Next
 * sees the container's internal port, not the host-mapped one the
 * browser is talking to. Preserves `?next=` for post-login return.
 */
function buildLogoutResponse(request: NextRequest): NextResponse {
  const next = request.nextUrl.searchParams.get("next");
  const location =
    next && next.startsWith("/")
      ? `${ROUTES.login}?next=${encodeURIComponent(next)}`
      : ROUTES.login;

  const response = new NextResponse(null, {
    status: 303,
    headers: { Location: location },
  });
  response.cookies.delete(ACCESS_COOKIE);
  response.cookies.delete(REFRESH_COOKIE);
  return response;
}

export function GET(request: NextRequest): NextResponse {
  return buildLogoutResponse(request);
}

export function POST(request: NextRequest): NextResponse {
  return buildLogoutResponse(request);
}
