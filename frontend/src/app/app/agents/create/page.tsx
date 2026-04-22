import { getTranslations } from "next-intl/server";

import { AgentForm } from "@/components/agents/agent-form";
import { EmptyCredentialsCard } from "@/components/agents/empty-credentials-card";
import { BackLink } from "@/components/ui/back-link";
import { listLlmCredentials } from "@/lib/api/llm-credentials";
import { ROUTES } from "@/lib/config";

import { createAgentAction } from "./actions";

export default async function CreateAgentPage() {
  const t = await getTranslations("admin.agents");
  const credentials = await listLlmCredentials();

  return (
    <main className="min-h-screen bg-background px-4 py-6 md:px-6 md:py-10">
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-6">
        <BackLink href={ROUTES.adminAgents} label={t("backToAgents")} />

        <header className="flex flex-col gap-1">
          <h1 className="text-2xl font-semibold text-text-05">
            {t("createTitle")}
          </h1>
          <p className="text-sm text-text-03">{t("createDescription")}</p>
        </header>

        {credentials.length === 0 ? (
          <EmptyCredentialsCard />
        ) : (
          <AgentForm
            credentials={credentials}
            initialValues={{
              name: "",
              description: "",
              icon: "",
              system_prompt: "",
              model_name: "",
              model_settings: "",
              tools: [],
              starter_messages: [],
              is_public: false,
              is_active: true,
              llm_credential_id: credentials[0].id,
            }}
            action={createAgentAction}
          />
        )}
      </div>
    </main>
  );
}
