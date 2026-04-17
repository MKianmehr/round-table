import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

import {
  ACCESS_COOKIE,
  ACCESS_COOKIE_MAX_AGE,
  REFRESH_COOKIE,
  REFRESH_COOKIE_MAX_AGE,
} from "@/lib/config";
import { BASE_COOKIE_OPTIONS, mergeCookieHeader } from "@/lib/auth/cookies";
import { refreshTokens } from "@/lib/auth/refresh";

/**
 * Auth-gate proxy. The one place in the app that can both set response
 * cookies AND rewrite forwarded request headers, so refreshing here lets
 * downstream Server Components read the fresh bearer on the same request.
 *
 * Login redirect uses 303 so an expired-session POST (e.g. a Server Action
 * with stale cookies) is rewritten to GET /auth/login by the browser.
 */
export async function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;

  if (pathname.startsWith("/auth")) return NextResponse.next();

  const accessToken = request.cookies.get(ACCESS_COOKIE)?.value;
  if (accessToken) return NextResponse.next();

  const refreshToken = request.cookies.get(REFRESH_COOKIE)?.value;
  if (refreshToken) {
    const tokens = await refreshTokens(refreshToken);
    if (tokens) {
      const forwardedHeaders = new Headers(request.headers);
      forwardedHeaders.set(
        "cookie",
        mergeCookieHeader(request.cookies, {
          [ACCESS_COOKIE]: tokens.access_token,
          [REFRESH_COOKIE]: tokens.refresh_token,
        }),
      );

      const response = NextResponse.next({
        request: { headers: forwardedHeaders },
      });
      response.cookies.set(ACCESS_COOKIE, tokens.access_token, {
        ...BASE_COOKIE_OPTIONS,
        maxAge: ACCESS_COOKIE_MAX_AGE,
      });
      response.cookies.set(REFRESH_COOKIE, tokens.refresh_token, {
        ...BASE_COOKIE_OPTIONS,
        maxAge: REFRESH_COOKIE_MAX_AGE,
      });
      return response;
    }
  }

  const loginUrl = request.nextUrl.clone();
  loginUrl.pathname = "/auth/login";
  loginUrl.search = `?next=${encodeURIComponent(pathname + search)}`;
  const redirect = NextResponse.redirect(loginUrl, 303);
  redirect.cookies.delete(ACCESS_COOKIE);
  redirect.cookies.delete(REFRESH_COOKIE);
  return redirect;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.svg$|.*\\.png$).*)"],
};
