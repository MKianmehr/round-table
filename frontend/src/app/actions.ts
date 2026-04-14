"use server";

import { redirect } from "next/navigation";

import { clearAuthCookies } from "@/lib/auth/cookies";
import { ROUTES } from "@/lib/config";

/**
 * Clear the session cookies and send the user back to the login page.
 * Used by the logout button on the home placeholder.
 */
export async function logoutAction(): Promise<void> {
  await clearAuthCookies();
  redirect(ROUTES.login);
}
