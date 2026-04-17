import { Cpu, Plus } from "lucide-react";
import Link from "next/link";
import { getTranslations } from "next-intl/server";

import { PageHeader } from "@/components/admin/page-header";
import { buttonClassName } from "@/components/ui/button-classes";
import {
  listLlmCredentials,
  listLlmProviders,
} from "@/lib/api/llm-credentials";
import { ROUTES } from "@/lib/config";

import { LlmCredentials } from "./llm-credentials";

/**
 * Dashboard page listing the current user's LLM credentials plus cards to
 * add a new one per well-known provider. Two `apiFetch` calls run in
 * parallel; both are needed above the fold so a single round-trip gate
 * is simpler than two granular Suspense boundaries.
 */
export default async function LlmCredentialsPage() {
  const t = await getTranslations("admin.llm");
  const [credentials, providers] = await Promise.all([
    listLlmCredentials(),
    listLlmProviders(),
  ]);

  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("description")}
        icon={Cpu}
        action={
          <Link href={ROUTES.createLlmCredential} className={buttonClassName()}>
            <Plus className="h-4 w-4" aria-hidden />
            {t("newConfig")}
          </Link>
        }
      />
      <LlmCredentials credentials={credentials} providers={providers} />
    </>
  );
}
