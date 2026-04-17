import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";

import { listLlmProviders } from "@/lib/api/llm-credentials";
import { ROUTES } from "@/lib/config";

import { CreateForm } from "./create-form";

interface CreateLlmCredentialPageProps {
  searchParams: Promise<{
    provider?: string;
  }>;
}

/**
 * Create page for a new LLM credential. Reached from the dashboard's
 * "+ New LLM" button or a "Use {provider}" card (preselects via
 * `?provider=`). On save, the Server Action always returns to the
 * dashboard — there's no distinction between flows.
 */
export default async function CreateLlmCredentialPage({
  searchParams,
}: CreateLlmCredentialPageProps) {
  const { provider: providerParam } = await searchParams;

  const t = await getTranslations("admin.llm");
  const providers = await listLlmProviders();
  if (providers.length === 0) notFound();

  const selected =
    providers.find((p) => p.name === providerParam) ?? providers[0];

  return (
    <main className="min-h-screen bg-background px-4 py-6 md:px-6 md:py-10">
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-6">
        <Link
          href={ROUTES.adminLlmCredentials}
          className="inline-flex w-fit items-center gap-1.5 text-sm text-text-03 transition hover:text-text-05"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden />
          {t("backToConfigs")}
        </Link>

        <header className="flex flex-col gap-1">
          <h1 className="text-2xl font-semibold text-text-05">
            {t("createTitle")}
          </h1>
          <p className="text-sm text-text-03">{t("createDescription")}</p>
        </header>

        <CreateForm providers={providers} initialProvider={selected} />
      </div>
    </main>
  );
}
