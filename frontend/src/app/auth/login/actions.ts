"use server";

import { getTranslations } from "next-intl/server";
import { redirect } from "next/navigation";

import { ApiError } from "@/lib/api/client";
import { loginRequest } from "@/lib/api/auth";
import { setAuthCookies } from "@/lib/auth/cookies";
import { buildLoginSchema } from "@/lib/auth/schemas";
import { ROUTES } from "@/lib/config";
import type { LoginState } from "@/types/auth";

type LoginT = Awaited<ReturnType<typeof getTranslations<"auth.login">>>;

/**
 * Map a backend error into a user-facing string. Keeps copy in one place and
 * mirrors Onyx's `EmailPasswordForm.tsx:154-167` style.
 */
function mapAuthError(err: unknown, t: LoginT): string {
  if (err instanceof ApiError) {
    if (err.status === 401) return t("errors.invalidCredentials");
    if (err.status === 422) return t("errors.validationFailed");
    if (err.status === 429) return t("errors.tooManyRequests");

    // Fall through to the backend's own error string when it supplies one —
    // these come from FastAPI's validation layer and are usually human-readable.
    const detail =
      err.detail && typeof err.detail === "object" && "detail" in err.detail
        ? (err.detail as { detail: unknown }).detail
        : null;
    if (typeof detail === "string" && detail.trim().length > 0) return detail;
  }
  return t("errors.generic");
}

/**
 * Server Action invoked by the login form.
 *
 * Flow:
 *   1. Parse form fields with Zod → surface per-field errors via state.
 *   2. POST /api/v1/auth/login → on success, store tokens as httpOnly cookies.
 *   3. Redirect to the home page (or `?next=` if present).
 *
 * On any error, return a new `LoginState` so `useActionState` can render it.
 * `redirect()` throws, so it must live outside the try/catch.
 */
export async function loginAction(
  _previousState: LoginState,
  formData: FormData,
): Promise<LoginState> {
  const t = await getTranslations("auth.login");

  const rawEmail = formData.get("email");
  const rawPassword = formData.get("password");
  const nextParam = formData.get("next");

  const schema = buildLoginSchema({
    emailInvalid: t("validation.emailInvalid"),
    passwordRequired: t("validation.passwordRequired"),
  });
  const parsed = schema.safeParse({
    email: typeof rawEmail === "string" ? rawEmail : "",
    password: typeof rawPassword === "string" ? rawPassword : "",
  });

  if (!parsed.success) {
    return {
      fieldErrors: parsed.error.flatten().fieldErrors,
      values: {
        email: typeof rawEmail === "string" ? rawEmail : undefined,
      },
    };
  }

  try {
    const tokens = await loginRequest(parsed.data);
    await setAuthCookies(tokens);
  } catch (err) {
    return {
      error: mapAuthError(err, t),
      values: { email: parsed.data.email },
    };
  }

  const next =
    typeof nextParam === "string" && nextParam.startsWith("/")
      ? nextParam
      : ROUTES.home;
  redirect(next);
}
