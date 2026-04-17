import { cn } from "@/lib/utils/cn";

interface ErrorAlertProps {
  className?: string;
  children: React.ReactNode;
}

/** Inline error banner. Shared by forms and dialogs — same token
 *  treatment across the app: soft error background, subtle border. */
export function ErrorAlert({ className, children }: ErrorAlertProps) {
  return (
    <div
      role="alert"
      className={cn(
        "rounded-(--radius-control) border border-error/30 bg-error-bg px-3 py-2 text-sm text-error",
        className,
      )}
    >
      {children}
    </div>
  );
}
