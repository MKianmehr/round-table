"use client";

import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

type IconButtonVariant = "ghost" | "danger";
type IconButtonSize = "sm" | "md";

interface IconButtonProps
  extends Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "children"> {
  /** Accessible label — required because the content is icon-only. */
  "aria-label": string;
  /** The icon to render — typically a lucide-react component. */
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  variant?: IconButtonVariant;
  size?: IconButtonSize;
}

/**
 * Bare-icon action button. Used for row-level actions (edit, delete) where
 * the full `Button` treatment (arrow, pending spinner, fill) would be noise.
 * Project rule bans raw `<button>`, so rows/cards go through this primitive.
 */
export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(
  function IconButton(
    { className, icon: Icon, variant = "ghost", size = "md", type = "button", ...props },
    ref,
  ) {
    const sizeClasses = size === "sm" ? "h-7 w-7" : "h-9 w-9";
    const iconSize = size === "sm" ? "h-3.5 w-3.5" : "h-4 w-4";
    return (
      <button
        ref={ref}
        type={type}
        className={cn(
          "inline-flex items-center justify-center rounded-(--radius-control) transition",
          "focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-background-tint",
          "disabled:cursor-not-allowed disabled:opacity-50",
          sizeClasses,
          variant === "ghost" &&
            "text-text-03 hover:bg-background hover:text-text-05 focus:ring-accent/30",
          variant === "danger" &&
            "text-error hover:bg-error-bg focus:ring-error/40",
          className,
        )}
        {...props}
      >
        <Icon className={iconSize} aria-hidden />
      </button>
    );
  },
);
