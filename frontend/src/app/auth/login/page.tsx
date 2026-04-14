import { redirect } from "next/navigation";

import { LoginText } from "@/components/auth/login-text";
import { hasSession } from "@/lib/auth/session";
import { ROUTES } from "@/lib/config";

import { LoginForm } from "./login-form";

interface LoginPageProps {
  searchParams: Promise<{ next?: string }>;
}

/**
 * Server component for `/auth/login`.
 * - If the user already has a session, bounce them home.
 * - Otherwise render the login card (header + form).
 */
export default async function LoginPage({ searchParams }: LoginPageProps) {
  if (await hasSession()) {
    redirect(ROUTES.home);
  }

  const { next } = await searchParams;

  return (
    <div className="flex w-full flex-col gap-6">
      <LoginText />
      <LoginForm next={next} />
    </div>
  );
}
