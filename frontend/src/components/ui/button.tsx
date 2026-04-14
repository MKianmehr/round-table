"use client";

import { ArrowRight, Loader2 } from "lucide-react";
import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  /** Show a right-side arrow icon when idle. */
  showArrow?: boolean;
  /** Render a spinner and disable interaction. */
  pending?: boolean;
  /** Full-width variant (default true on the login submit). */
  block?: boolean;
}

/**
 * Primary action button. Matches Onyx's filled/arrow treatment:
 *   [  Sign In           →  ]
 * When `pending`, the arrow swaps to a spinner and the button is disabled.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      children,
      className,
      disabled,
      pending,
      showArrow = true,
      block = true,
      type = "button",
      ...props
    },
    ref,
  ) {
    const isDisabled = disabled || pending;
    return (
      <button
        ref={ref}
        type={type}
        disabled={isDisabled}
        aria-busy={pending || undefined}
        className={cn(
          "group inline-flex items-center justify-center gap-2 rounded-(--radius-control)",
          "bg-accent px-4 py-2.5 text-sm font-medium text-accent-foreground",
          "transition hover:bg-accent-hover",
          "focus:outline-none focus:ring-2 focus:ring-accent/40 focus:ring-offset-2 focus:ring-offset-background-tint",
          "disabled:cursor-not-allowed disabled:opacity-60",
          block && "w-full",
          className,
        )}
        {...props}
      >
        <span>{children}</span>
        {pending ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
        ) : showArrow ? (
          <ArrowRight
            className="h-4 w-4 transition group-hover:translate-x-0.5"
            aria-hidden
          />
        ) : null}
      </button>
    );
  },
);
