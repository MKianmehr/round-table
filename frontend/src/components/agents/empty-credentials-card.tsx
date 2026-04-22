import { Plus } from "lucide-react";
import Link from "next/link";
import { getTranslations } from "next-intl/server";

import { buttonClassName } from "@/components/ui/button-classes";
import { Card } from "@/components/ui/card";
import { ROUTES } from "@/lib/config";

export async function EmptyCredentialsCard() {
  const t = await getTranslations("admin.agents");
  return (
    <Card>
      <h2 className="text-lg font-semibold text-text-05">
        {t("noCredentialsTitle")}
      </h2>
      <p className="mt-2 text-sm text-text-03">{t("noCredentialsBody")}</p>
      <div className="mt-5">
        <Link
          href={ROUTES.createLlmCredential}
          className={buttonClassName("primary")}
        >
          <Plus className="h-4 w-4" aria-hidden />
          {t("addCredentialCta")}
        </Link>
      </div>
    </Card>
  );
}
