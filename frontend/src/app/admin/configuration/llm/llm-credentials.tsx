import { getTranslations } from "next-intl/server";

import { ExistingCredentialCard } from "@/components/llm/existing-credential-card";
import { ProviderCard } from "@/components/llm/provider-card";
import type { LlmCredential, LlmProviderDescriptor } from "@/types/llm";

interface LlmCredentialsProps {
  credentials: LlmCredential[];
  providers: LlmProviderDescriptor[];
}

/**
 * Page body: "Your LLMs" grid on top, "Available providers" grid below.
 * Server Component — the card-level state (delete dialog) lives inside
 * `ExistingCredentialCard`.
 */
export async function LlmCredentials({
  credentials,
  providers,
}: LlmCredentialsProps) {
  const t = await getTranslations("admin.llm");

  return (
    <div className="flex flex-col gap-10">
      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold text-text-05">{t("existing")}</h2>
        {credentials.length === 0 ? (
          <p className="text-sm text-text-03">{t("empty")}</p>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {credentials.map((credential) => (
              <ExistingCredentialCard
                key={credential.id}
                credential={credential}
                provider={providers.find((p) => p.name === credential.provider)}
                deleteLabel={t("deleteLabel")}
              />
            ))}
          </div>
        )}
      </section>

      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold text-text-05">
          {t("availableProviders")}
        </h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {providers.map((provider) => (
            <ProviderCard
              key={provider.name}
              provider={provider}
              addLabel={t("addProvider")}
            />
          ))}
        </div>
      </section>
    </div>
  );
}
