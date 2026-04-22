import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";

import { AgentForm } from "@/components/agents/agent-form";
import { BackLink } from "@/components/ui/back-link";
import { getAgent } from "@/lib/api/agents";
import { ApiError } from "@/lib/api/client";
import { listLlmCredentials } from "@/lib/api/llm-credentials";
import { ROUTES } from "@/lib/config";

import { updateAgentAction } from "./actions";

interface EditAgentPageProps {
  params: Promise<{ id: string }>;
}

export default async function EditAgentPage({ params }: EditAgentPageProps) {
  const { id } = await params;
  const t = await getTranslations("admin.agents");

  const [agent, credentials] = await Promise.all([
    getAgent(id).catch((err) => {
      if (err instanceof ApiError && err.status === 404) notFound();
      throw err;
    }),
    listLlmCredentials(),
  ]);

  const boundAction = updateAgentAction.bind(null, id);

  return (
    <main className="min-h-screen bg-background px-4 py-6 md:px-6 md:py-10">
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-6">
        <BackLink href={ROUTES.adminAgents} label={t("backToAgents")} />

        <header className="flex flex-col gap-1">
          <h1 className="text-2xl font-semibold text-text-05">
            {t("editTitle")}
          </h1>
          <p className="text-sm text-text-03">{t("editDescription")}</p>
        </header>

        <AgentForm
          credentials={credentials}
          initialValues={{
            name: agent.name,
            description: agent.description ?? "",
            icon: agent.icon ?? "",
            system_prompt: agent.system_prompt,
            model_name: agent.model_name,
            model_settings:
              Object.keys(agent.model_settings).length === 0
                ? ""
                : JSON.stringify(agent.model_settings, null, 2),
            tools: agent.tools,
            starter_messages: agent.starter_messages,
            is_public: agent.is_public,
            is_active: agent.is_active,
            llm_credential_id: agent.llm_credential_id,
          }}
          action={boundAction}
        />
      </div>
    </main>
  );
}
