"use client";

import { useEffect, useRef } from "react";

import { cn } from "@/lib/utils/cn";

type PopoverSide = "top" | "bottom";
type PopoverAlign = "start" | "end";

interface PopoverProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** The element that toggles the popover (a `Button`, `IconButton`, etc.). */
  trigger: React.ReactNode;
  children: React.ReactNode;
  side?: PopoverSide;
  align?: PopoverAlign;
  /** Width utility to force on the floating panel (e.g. `w-80`). Default
   *  matches the trigger width. */
  panelClassName?: string;
  /** Label the floating region for assistive tech. */
  "aria-label"?: string;
}

/**
 * Lightweight anchored popover. The content floats above/below the trigger
 * via absolute positioning inside a `relative` wrapper — no portal, no
 * dependency on `@floating-ui` or radix. ESC closes; a click outside the
 * wrapper closes; clicking on the trigger is the caller's responsibility
 * (they pass a button that calls `onOpenChange(!open)`).
 */
export function Popover({
  open,
  onOpenChange,
  trigger,
  children,
  side = "top",
  align = "end",
  panelClassName,
  ...rest
}: PopoverProps) {
  const wrapperRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;

    const onPointerDown = (event: MouseEvent) => {
      const target = event.target as Node | null;
      if (!target) return;
      if (wrapperRef.current && !wrapperRef.current.contains(target)) {
        onOpenChange(false);
      }
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onOpenChange(false);
    };

    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, onOpenChange]);

  return (
    <div ref={wrapperRef} className="relative inline-flex">
      {trigger}
      {open ? (
        <div
          role="dialog"
          aria-label={rest["aria-label"]}
          className={cn(
            "absolute z-40 min-w-64 rounded-(--radius-card) border border-border-01 bg-background-tint p-1 shadow-(--shadow-card)",
            side === "top" ? "bottom-full mb-2" : "top-full mt-2",
            align === "start" ? "left-0" : "right-0",
            panelClassName,
          )}
        >
          {children}
        </div>
      ) : null}
    </div>
  );
}
