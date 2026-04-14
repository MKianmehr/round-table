"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";

import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { Button } from "@/components/ui/button";
import type { LoginState } from "@/types/auth";

import { loginAction } from "./actions";

interface LoginFormProps {
  /** Optional redirect target after successful login. */
  next?: string;
}

const initialState: LoginState = {};

/**
 * Client-side login form. Uses React 19's `useActionState` to drive
 * server-side validation and submission, with no client fetch logic of its
 * own — the Server Action owns the backend call and cookie writes.
 */
export function LoginForm({ next }: LoginFormProps) {
  const t = useTranslations("auth.login");
  const [state, formAction, pending] = useActionState(
    loginAction,
    initialState,
  );

  return (
    <form action={formAction} className="flex flex-col gap-4" noValidate>
      {next ? <input type="hidden" name="next" value={next} /> : null}

      {state.error ? (
        <div
          role="alert"
          className="rounded-(--radius-control) border border-error/30 bg-error-bg px-3 py-2 text-sm text-error"
        >
          {state.error}
        </div>
      ) : null}

      <FormField
        label={t("emailLabel")}
        htmlFor="email"
        error={state.fieldErrors?.email?.[0]}
      >
        <Input
          id="email"
          name="email"
          type="email"
          autoComplete="email"
          placeholder={t("emailPlaceholder")}
          defaultValue={state.values?.email}
          invalid={Boolean(state.fieldErrors?.email)}
          aria-describedby={
            state.fieldErrors?.email ? "email-error" : undefined
          }
          disabled={pending}
        />
      </FormField>

      <FormField
        label={t("passwordLabel")}
        htmlFor="password"
        error={state.fieldErrors?.password?.[0]}
      >
        <PasswordInput
          id="password"
          name="password"
          autoComplete="current-password"
          placeholder={"\u2217\u2217\u2217\u2217\u2217\u2217\u2217\u2217\u2217\u2217\u2217\u2217"}
          invalid={Boolean(state.fieldErrors?.password)}
          aria-describedby={
            state.fieldErrors?.password ? "password-error" : undefined
          }
          disabled={pending}
        />
      </FormField>

      <Button type="submit" pending={pending} className="mt-1">
        {t("submit")}
      </Button>
    </form>
  );
}
