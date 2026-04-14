import * as z from "zod";

/**
 * Messages consumed by `buildLoginSchema`. Kept as a tiny interface so
 * callers can supply strings from any source (next-intl `t`, a hardcoded
 * object in tests, etc.) without this module taking a dependency on
 * next-intl directly.
 */
export interface LoginSchemaMessages {
  emailInvalid: string;
  passwordRequired: string;
}

/**
 * Login form schema factory.
 *
 * We only enforce "non-empty" + "valid email shape" on the client. Password
 * strength is the backend's responsibility — for login, we just pass it
 * through so the user sees the API's "Invalid email or password" message if
 * the login fails, rather than pre-emptively blocking valid existing
 * passwords that might predate any new strength rules.
 *
 * Returned as a factory (not a module-level const) so each call can inject
 * request-scoped translated messages from next-intl's `getTranslations`.
 */
export function buildLoginSchema(messages: LoginSchemaMessages) {
  return z.object({
    email: z.email(messages.emailInvalid).trim().toLowerCase(),
    password: z.string().min(1, messages.passwordRequired),
  });
}

export type LoginInput = z.infer<ReturnType<typeof buildLoginSchema>>;
