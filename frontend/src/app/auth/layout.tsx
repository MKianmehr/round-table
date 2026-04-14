import { AuthFlowContainer } from "@/components/auth/auth-flow-container";

/**
 * Shared shell for every `/auth/*` route — wraps children in the centered
 * card with the brand logo.
 */
export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <AuthFlowContainer>{children}</AuthFlowContainer>;
}
