"use client";

import { useTranslations } from "next-intl";
import { useState, useTransition } from "react";

import { deleteLlmCredentialAction } from "@/app/admin/configuration/llm/actions";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";

interface DeleteCredentialDialogProps {
  credentialId: string;
  credentialName: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/** Destructive-confirmation dialog for deleting an LLM credential. */
export function DeleteCredentialDialog({
  credentialId,
  credentialName,
  open,
  onOpenChange,
}: DeleteCredentialDialogProps) {
  const t = useTranslations("admin.llm");
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  const handleOpenChange = (next: boolean) => {
    if (!next) setError(null);
    onOpenChange(next);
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
    <ConfirmDialog
      open={open}
      onOpenChange={handleOpenChange}
      title={t("delete.confirmTitle")}
      body={t("delete.confirmBody", { name: credentialName })}
      confirmLabel={t("delete.confirmSubmit")}
      cancelLabel={t("delete.cancel")}
      onConfirm={handleConfirm}
      error={error}
      pending={pending}
    />
  );
}
