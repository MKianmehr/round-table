import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

import { ACCESS_COOKIE, REFRESH_COOKIE } from "@/lib/config";

/**
 * Auth-gate proxy (the Next.js 16 replacement for middleware.ts).
 *
 * Strategy:
 * - Let unauthenticated users reach `/auth/*` pages.
 * - If a request has neither an access nor a refresh cookie, redirect to
 *   `/auth/login?next=<original path>` so the user lands back here.
 * - If only the refresh cookie is present, pass through — the underlying
 *   Server Component's `apiFetch` will handle the access-token refresh.
 */
export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;

  const isPublicRoute = pathname.startsWith("/auth");
  if (isPublicRoute) return NextResponse.next();

  const hasAccess = request.cookies.has(ACCESS_COOKIE);
  const hasRefresh = request.cookies.has(REFRESH_COOKIE);
  if (hasAccess || hasRefresh) return NextResponse.next();

  const loginUrl = request.nextUrl.clone();
  loginUrl.pathname = "/auth/login";
  loginUrl.search = `?next=${encodeURIComponent(pathname + search)}`;
  return NextResponse.redirect(loginUrl);
}

export const config = {
  // Exclude Next's internal assets so the proxy only runs on real pages.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.svg$|.*\\.png$).*)"],
};
