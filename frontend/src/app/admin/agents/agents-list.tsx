import { getTranslations } from "next-intl/server";

import { AgentCard } from "@/components/agents/agent-card";
import type { Agent } from "@/types/agent";
import type { LlmCredential } from "@/types/llm";

interface AgentsListProps {
  agents: Agent[];
  credentials: LlmCredential[];
}

export async function AgentsList({ agents, credentials }: AgentsListProps) {
  const t = await getTranslations("admin.agents");

  if (agents.length === 0) {
    return <p className="text-sm text-text-03">{t("empty")}</p>;
  }

  const credentialsById = new Map(credentials.map((c) => [c.id, c]));

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
      {agents.map((agent) => (
        <AgentCard
          key={agent.id}
          agent={agent}
          credential={credentialsById.get(agent.llm_credential_id)}
        />
      ))}
    </div>
  );
}
