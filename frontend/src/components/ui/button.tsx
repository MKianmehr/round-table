"use client";

import { ArrowRight, Loader2 } from "lucide-react";
import { forwardRef } from "react";

import {
  buttonClassName,
  type ButtonVariant,
} from "@/components/ui/button-classes";
import { cn } from "@/lib/utils/cn";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  /** Show a right-side arrow icon when idle (primary only by default). */
  showArrow?: boolean;
  /** Render a spinner and disable interaction. */
  pending?: boolean;
  /** Full-width. Defaults to true for primary, false otherwise. */
  block?: boolean;
}

/**
 * Primary action button. Variants: `primary` (accent + arrow), `secondary`
 * (outline, e.g. Cancel), `danger` (error fill, destructive confirms).
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      children,
      className,
      disabled,
      pending,
      variant = "primary",
      showArrow,
      block,
      type = "button",
      ...props
    },
    ref,
  ) {
    const isDisabled = disabled || pending;
    const arrow = showArrow ?? variant === "primary";
    const fullWidth = block ?? variant === "primary";
    return (
      <button
        ref={ref}
        type={type}
        disabled={isDisabled}
        aria-busy={pending || undefined}
        className={cn(buttonClassName(variant), fullWidth && "w-full", className)}
        {...props}
      >
        {children}
        {pending ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
        ) : arrow ? (
          <ArrowRight
            className="h-4 w-4 transition group-hover:translate-x-0.5"
            aria-hidden
          />
        ) : null}
      </button>
    );
  },
);
