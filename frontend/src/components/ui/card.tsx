import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

type CardVariant = "filled" | "dashed";

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: CardVariant;
  interactive?: boolean;
}

/**
 * Neutral container. `filled` is the default — solid border, background
 * tint, soft shadow. `dashed` is the "add a thing" affordance: translucent
 * border, no shadow. `interactive` adds hover/focus affordances for
 * card-as-link usage.
 */
export const Card = forwardRef<HTMLDivElement, CardProps>(function Card(
  { className, variant = "filled", interactive, ...props },
  ref,
) {
  return (
    <div
      ref={ref}
      className={cn(
        "flex flex-col rounded-(--radius-card) bg-background-tint p-5",
        variant === "filled" && "border border-border-01 shadow-(--shadow-card)",
        variant === "dashed" && "border-2 border-dashed border-border-02",
        interactive &&
          "transition hover:border-border-02 hover:-translate-y-px focus-within:ring-2 focus-within:ring-accent/20",
        className,
      )}
      {...props}
    />
  );
});

export function CardHeader({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("flex items-start justify-between gap-3", className)}
      {...props}
    />
  );
}

export function CardTitle({
  className,
  ...props
}: React.HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h3
      className={cn("text-sm font-semibold text-text-05", className)}
      {...props}
    />
  );
}

export function CardDescription({
  className,
  ...props
}: React.HTMLAttributes<HTMLParagraphElement>) {
  return (
    <p className={cn("text-xs text-text-03", className)} {...props} />
  );
}
