"use client";

import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

interface CheckboxProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "type"> {
  label: string;
  help?: string;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(
  function Checkbox({ className, id, label, help, disabled, ...props }, ref) {
    const helpId = help ? `${id}-help` : undefined;
    return (
      <label
        htmlFor={id}
        className={cn(
          "flex cursor-pointer items-start gap-3 rounded-(--radius-control) p-2 -m-2 transition",
          disabled
            ? "cursor-not-allowed opacity-60"
            : "hover:bg-background",
          className,
        )}
      >
        <input
          ref={ref}
          id={id}
          type="checkbox"
          disabled={disabled}
          aria-describedby={helpId}
          className={cn(
            "mt-0.5 h-4 w-4 shrink-0 rounded-(--radius-control) border border-border-02",
            "bg-background-tint text-accent accent-(--accent)",
            "focus:outline-none focus:ring-2 focus:ring-accent/30",
            "disabled:cursor-not-allowed",
          )}
          {...props}
        />
        <span className="flex min-w-0 flex-col gap-0.5">
          <span className="text-sm font-medium text-text-05">{label}</span>
          {help ? (
            <span id={helpId} className="text-xs text-text-03">
              {help}
            </span>
          ) : null}
        </span>
      </label>
    );
  },
);
