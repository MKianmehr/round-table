"use client";

import { Eye, EyeOff } from "lucide-react";
import { useTranslations } from "next-intl";
import { forwardRef, useState } from "react";

import { cn } from "@/lib/utils/cn";

interface PasswordInputProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "type"> {
  invalid?: boolean;
}

/**
 * Password field with a show/hide toggle. Mirrors Onyx's
 * `PasswordInputTypeIn` behavior (eye icon flips visibility, placeholder is
 * a string of U+2217 asterisks).
 */
export const PasswordInput = forwardRef<HTMLInputElement, PasswordInputProps>(
  function PasswordInput({ className, invalid, ...props }, ref) {
    const t = useTranslations("common");
    const [visible, setVisible] = useState(false);
    const Icon = visible ? EyeOff : Eye;

    return (
      <div className="relative w-full">
        <input
          ref={ref}
          type={visible ? "text" : "password"}
          aria-invalid={invalid || undefined}
          className={cn(
            "w-full rounded-(--radius-control) border bg-background-tint px-3 py-2.5 pr-10 text-sm text-text-05",
            "placeholder:text-text-01 outline-none transition",
            invalid
              ? "border-error focus:border-error focus:ring-2 focus:ring-error/30"
              : "border-border-01 focus:border-border-02 focus:ring-2 focus:ring-accent/15",
            "disabled:cursor-not-allowed disabled:opacity-60",
            className,
          )}
          {...props}
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? t("passwordHide") : t("passwordShow")}
          tabIndex={-1}
          className={cn(
            "absolute inset-y-0 right-2 my-auto flex h-8 w-8 items-center justify-center",
            "rounded-md text-text-01 transition hover:text-text-05",
            "focus:outline-none focus:ring-2 focus:ring-accent/30",
          )}
        >
          <Icon className="h-4 w-4" aria-hidden />
        </button>
      </div>
    );
  },
);
