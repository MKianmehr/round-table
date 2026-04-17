"use client";

import { Trash2 } from "lucide-react";
import { useState } from "react";

import { DeleteCredentialDialog } from "@/components/llm/delete-credential-dialog";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { IconButton } from "@/components/ui/icon-button";
import type { LlmCredential, LlmProviderDescriptor } from "@/types/llm";

interface ExistingCredentialCardProps {
  credential: LlmCredential;
  provider: LlmProviderDescriptor | undefined;
  deleteLabel: string;
}

export function ExistingCredentialCard({
  credential,
  provider,
  deleteLabel,
}: ExistingCredentialCardProps) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const providerLabel = provider?.display_name ?? credential.provider;

  return (
    <>
      <Card>
        <CardHeader>
          <div className="flex flex-col gap-1">
            <CardTitle>{credential.name}</CardTitle>
            <CardDescription>{providerLabel}</CardDescription>
          </div>
          <IconButton
            aria-label={`${deleteLabel} ${credential.name}`}
            icon={Trash2}
            variant="danger"
            size="sm"
            onClick={() => setDialogOpen(true)}
          />
        </CardHeader>
        {credential.description ? (
          <p className="mt-3 text-xs text-text-03">{credential.description}</p>
        ) : null}
      </Card>
      <DeleteCredentialDialog
        credentialId={credential.id}
        credentialName={credential.name}
        open={dialogOpen}
        onOpenChange={setDialogOpen}
      />
    </>
  );
}
