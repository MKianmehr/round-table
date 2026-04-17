"use client";

import { ChevronDown } from "lucide-react";
import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  invalid?: boolean;
}

/**
 * Themed native `<select>`. Matches the `Input` treatment (same border,
 * focus ring, disabled opacity) so forms stay visually consistent.
 * Native element over a headless popover — the option set is small and
 * accessibility is free.
 */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  function Select({ className, invalid, children, ...props }, ref) {
    return (
      <div className="relative">
        <select
          ref={ref}
          aria-invalid={invalid || undefined}
          className={cn(
            "w-full appearance-none rounded-(--radius-control) border bg-background-tint px-3 py-2.5 pr-9 text-sm text-text-05",
            "outline-none transition",
            invalid
              ? "border-error focus:border-error focus:ring-2 focus:ring-error/30"
              : "border-border-01 focus:border-border-02 focus:ring-2 focus:ring-accent/15",
            "disabled:cursor-not-allowed disabled:opacity-60",
            className,
          )}
          {...props}
        >
          {children}
        </select>
        <ChevronDown
          className="pointer-events-none absolute top-1/2 right-3 h-4 w-4 -translate-y-1/2 text-text-03"
          aria-hidden
        />
      </div>
    );
  },
);
