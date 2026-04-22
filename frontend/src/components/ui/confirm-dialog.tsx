"use client";

import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { type ButtonVariant } from "@/components/ui/button-classes";
import { ErrorAlert } from "@/components/ui/error-alert";

interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  body: string;
  confirmLabel: string;
  cancelLabel: string;
  onConfirm: () => void;
  variant?: Extract<ButtonVariant, "danger" | "primary">;
  error?: string | null;
  pending?: boolean;
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  body,
  confirmLabel,
  cancelLabel,
  onConfirm,
  variant = "danger",
  error,
  pending,
}: ConfirmDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  const close = () => onOpenChange(false);

  return (
    <dialog
      ref={dialogRef}
      onClose={close}
      onCancel={close}
      className="m-auto w-full max-w-md rounded-(--radius-card) bg-background-tint p-0 text-text-05 shadow-(--shadow-card) backdrop:bg-foreground/40"
    >
      {/* `method="dialog"` auto-closes on submit; stop it so our own handlers run. */}
      <form
        method="dialog"
        className="flex flex-col gap-4 p-6"
        onSubmit={(event) => event.preventDefault()}
      >
        <header className="flex flex-col gap-1">
          <h2 className="text-lg font-semibold text-text-05">{title}</h2>
          <p className="text-sm text-text-03">{body}</p>
        </header>

        {error ? <ErrorAlert>{error}</ErrorAlert> : null}

        <footer className="mt-2 flex items-center justify-end gap-2">
          <Button variant="secondary" onClick={close} disabled={pending}>
            {cancelLabel}
          </Button>
          <Button variant={variant} pending={pending} onClick={onConfirm}>
            {confirmLabel}
          </Button>
        </footer>
      </form>
    </dialog>
  );
}
