import { cn } from "@/lib/utils/cn";

export type ButtonVariant = "primary" | "secondary" | "danger";

/**
 * Shared button classes. Exported as a plain module (no `"use client"`) so
 * Server Components can style a `<Link>` to match the `<Button>` primitive
 * without duplicating Tailwind.
 */
export function buttonClassName(variant: ButtonVariant = "primary"): string {
  return cn(
    "group inline-flex items-center justify-center gap-2 rounded-(--radius-control)",
    "px-4 py-2.5 text-sm font-medium",
    "transition focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-background-tint",
    "disabled:cursor-not-allowed disabled:opacity-60",
    variant === "primary" &&
      "bg-accent text-accent-foreground hover:bg-accent-hover focus:ring-accent/40",
    variant === "secondary" &&
      "bg-background-tint text-text-05 ring-1 ring-border-01 hover:bg-background hover:ring-border-02 focus:ring-accent/20",
    variant === "danger" &&
      "bg-error text-accent-foreground hover:bg-error/90 focus:ring-error/40",
  );
}
