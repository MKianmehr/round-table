"use client";

import { useTranslations } from "next-intl";
import { useState, useTransition } from "react";

import { deleteAgentAction } from "@/app/admin/agents/actions";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";

interface DeleteAgentDialogProps {
  agentId: string;
  agentName: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function DeleteAgentDialog({
  agentId,
  agentName,
  open,
  onOpenChange,
}: DeleteAgentDialogProps) {
  const t = useTranslations("admin.agents");
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  const handleOpenChange = (next: boolean) => {
    if (!next) setError(null);
    onOpenChange(next);
  };

  const handleConfirm = () => {
    setError(null);
    startTransition(async () => {
      const result = await deleteAgentAction(agentId);
      if (result?.error === "not_found") {
        setError(t("errors.notFound"));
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
      body={t("delete.confirmBody", { name: agentName })}
      confirmLabel={t("delete.confirmSubmit")}
      cancelLabel={t("delete.cancel")}
      onConfirm={handleConfirm}
      error={error}
      pending={pending}
    />
  );
}
