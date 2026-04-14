"use client";

import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  invalid?: boolean;
}

/**
 * Themed text input. Keeps the Onyx "filled neutral" look — subtle border,
 * darker on focus, error ring in `--error` when `invalid` is set.
 */
export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { className, invalid, type = "text", ...props },
  ref,
) {
  return (
    <input
      ref={ref}
      type={type}
      aria-invalid={invalid || undefined}
      className={cn(
        "w-full rounded-(--radius-control) border bg-background-tint px-3 py-2.5 text-sm text-text-05",
        "placeholder:text-text-01 outline-none transition",
        invalid
          ? "border-error focus:border-error focus:ring-2 focus:ring-error/30"
          : "border-border-01 focus:border-border-02 focus:ring-2 focus:ring-accent/15",
        "disabled:cursor-not-allowed disabled:opacity-60",
        className,
      )}
      {...props}
    />
  );
});
