"use client";

import { Pencil, Trash2 } from "lucide-react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { useState } from "react";

import { DeleteAgentDialog } from "@/components/agents/delete-agent-dialog";
import { Card } from "@/components/ui/card";
import { IconButton } from "@/components/ui/icon-button";
import { ROUTES } from "@/lib/config";
import type { Agent } from "@/types/agent";
import type { LlmCredential } from "@/types/llm";
import { cn } from "@/lib/utils/cn";

interface AgentCardProps {
  agent: Agent;
  credential?: LlmCredential;
}

export function AgentCard({ agent, credential }: AgentCardProps) {
  const t = useTranslations("admin.agents");
  const [dialogOpen, setDialogOpen] = useState(false);

  const avatarFallback = agent.name.trim().charAt(0).toUpperCase() || "·";
  const credentialLabel = credential?.name ?? agent.llm_credential_id.slice(0, 8);

  return (
    <>
      <Card>
        <div className="flex items-start justify-between gap-3">
          <div className="flex min-w-0 items-start gap-3">
            <span
              aria-hidden
              className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-(--radius-control) bg-background text-base font-semibold text-text-05 ring-1 ring-border-01"
            >
              {agent.icon ? agent.icon : avatarFallback}
            </span>
            <div className="flex min-w-0 flex-col gap-1">
              <h3 className="truncate text-sm font-semibold text-text-05">
                {agent.name}
              </h3>
              <p className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-text-03">
                <span className="truncate">{agent.model_name}</span>
                <span aria-hidden>·</span>
                <span className="truncate">{credentialLabel}</span>
              </p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-1">
            <Link
              href={ROUTES.editAgent(agent.id)}
              aria-label={`${t("editLabel")} ${agent.name}`}
              className="inline-flex h-9 w-9 items-center justify-center rounded-(--radius-control) text-text-03 transition hover:bg-background hover:text-text-05 focus:outline-none focus:ring-2 focus:ring-accent/30"
            >
              <Pencil className="h-4 w-4" aria-hidden />
            </Link>
            <IconButton
              aria-label={`${t("deleteLabel")} ${agent.name}`}
              icon={Trash2}
              variant="danger"
              onClick={() => setDialogOpen(true)}
            />
          </div>
        </div>

        {agent.description ? (
          <p className="mt-3 line-clamp-2 text-xs text-text-03">
            {agent.description}
          </p>
        ) : null}

        <div className="mt-3 flex flex-wrap gap-1.5">
          <Pill tone={agent.is_public ? "accent" : "muted"}>
            {agent.is_public ? t("publicBadge") : t("privateBadge")}
          </Pill>
          <Pill tone={agent.is_active ? "success" : "error"}>
            {agent.is_active ? t("activeBadge") : t("inactiveBadge")}
          </Pill>
        </div>
      </Card>

      <DeleteAgentDialog
        agentId={agent.id}
        agentName={agent.name}
        open={dialogOpen}
        onOpenChange={setDialogOpen}
      />
    </>
  );
}

type PillTone = "accent" | "muted" | "success" | "error";

function Pill({
  tone,
  children,
}: {
  tone: PillTone;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ring-1",
        tone === "accent" && "bg-accent/10 text-accent ring-accent/20",
        tone === "muted" && "bg-background text-text-03 ring-border-01",
        tone === "success" && "bg-success/10 text-success ring-success/20",
        tone === "error" && "bg-error-bg text-error ring-error/20",
      )}
    >
      {children}
    </span>
  );
}
