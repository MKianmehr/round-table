"use client";

import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

interface TextareaProps
  extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  invalid?: boolean;
}

/** Themed multi-line input — same token treatment as `Input`. */
export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  function Textarea({ className, invalid, rows = 3, ...props }, ref) {
    return (
      <textarea
        ref={ref}
        rows={rows}
        aria-invalid={invalid || undefined}
        className={cn(
          "w-full resize-y rounded-(--radius-control) border bg-background-tint px-3 py-2.5 text-sm text-text-05",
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
  },
);
