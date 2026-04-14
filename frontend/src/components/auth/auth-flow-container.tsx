import { Logo } from "@/components/ui/logo";
import { cn } from "@/lib/utils/cn";

interface AuthFlowContainerProps {
  children: React.ReactNode;
  className?: string;
}

/**
 * Centered card shell used by every `/auth/*` page. Ports the layout of
 * Onyx's `AuthFlowContainer` (full-viewport bg, max-w-md card, brand logo,
 * rounded-card corners, soft shadow) into our Tailwind-v4 token system.
 */
export function AuthFlowContainer({
  children,
  className,
}: AuthFlowContainerProps) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-background p-4">
      <div
        className={cn(
          "flex w-full max-w-md flex-col items-start bg-background-tint p-6",
          "rounded-(--radius-card) shadow-(--shadow-card)",
          className,
        )}
      >
        <Logo size={44} />
        <div className="mt-3 w-full">{children}</div>
      </div>
    </div>
  );
}
