import { AdminShell } from "@/components/admin/admin-shell";

/**
 * Shared layout for every `/admin/*` route.
 *
 * No role check: authentication is already enforced by `src/proxy.ts`
 * (any user with a session cookie passes through), and each page's
 * `apiFetch` call will 401→refresh→retry or clear cookies if the session
 * has genuinely expired. The `/admin` URL prefix is a naming convention
 * borrowed from the Onyx reference, not an authorization boundary.
 */
export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <AdminShell>{children}</AdminShell>;
}
