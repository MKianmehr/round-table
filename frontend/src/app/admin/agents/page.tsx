import { Bot, Plus } from "lucide-react";
import Link from "next/link";
import { getTranslations } from "next-intl/server";

import { PageHeader } from "@/components/admin/page-header";
import { buttonClassName } from "@/components/ui/button-classes";
import { listAgents } from "@/lib/api/agents";
import { listLlmCredentials } from "@/lib/api/llm-credentials";
import { ROUTES } from "@/lib/config";

import { AgentsList } from "./agents-list";

export default async function AdminAgentsPage() {
  const t = await getTranslations("admin.agents");
  const [agents, credentials] = await Promise.all([
    listAgents(),
    listLlmCredentials(),
  ]);

  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("description")}
        icon={Bot}
        action={
          <Link href={ROUTES.createAgent} className={buttonClassName()}>
            <Plus className="h-4 w-4" aria-hidden />
            {t("newAgent")}
          </Link>
        }
      />
      <AgentsList agents={agents} credentials={credentials} />
    </>
  );
}
