"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState, useTransition } from "react";

import { Button } from "@/components/ui/button";
import { ErrorAlert } from "@/components/ui/error-alert";
import { deleteLlmCredentialAction } from "@/app/admin/configuration/llm/actions";

interface DeleteCredentialDialogProps {
  credentialId: string;
  credentialName: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/**
 * Destructive-confirmation dialog. Uses the browser's native `<dialog>` to
 * get focus-trap + scrim + ESC-to-close for free without pulling in a modal
 * library. When the feature grows a second dialog, extract a shared primitive.
 */
export function DeleteCredentialDialog({
  credentialId,
  credentialName,
  open,
  onOpenChange,
}: DeleteCredentialDialogProps) {
  const t = useTranslations("admin.llm");
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  const closeAndReset = () => {
    setError(null);
    onOpenChange(false);
  };

  const handleConfirm = () => {
    setError(null);
    startTransition(async () => {
      const result = await deleteLlmCredentialAction(credentialId);
      if (result?.error === "in_use") {
        setError(t("errors.inUse"));
        return;
      }
      if (result?.error) {
        setError(t("errors.generic"));
        return;
      }
      onOpenChange(false);
    });
  };

  return (
    <dialog
      ref={dialogRef}
      onClose={closeAndReset}
      onCancel={closeAndReset}
      className="m-auto w-full max-w-md rounded-(--radius-card) bg-background-tint p-0 text-text-05 shadow-(--shadow-card) backdrop:bg-foreground/40"
    >
      <form
        method="dialog"
        className="flex flex-col gap-4 p-6"
        onSubmit={(event) => event.preventDefault()}
      >
        <header className="flex flex-col gap-1">
          <h2 className="text-lg font-semibold text-text-05">
            {t("delete.confirmTitle")}
          </h2>
          <p className="text-sm text-text-03">
            {t("delete.confirmBody", { name: credentialName })}
          </p>
        </header>

        {error ? <ErrorAlert>{error}</ErrorAlert> : null}

        <footer className="mt-2 flex items-center justify-end gap-2">
          <Button
            variant="secondary"
            onClick={closeAndReset}
            disabled={pending}
          >
            {t("delete.cancel")}
          </Button>
          <Button variant="danger" pending={pending} onClick={handleConfirm}>
            {t("delete.confirmSubmit")}
          </Button>
        </footer>
      </form>
    </dialog>
  );
}
