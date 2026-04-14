import { getTranslations } from "next-intl/server";

/**
 * Header block for the login card: an H2 headline + muted subheading.
 * Mirrors Onyx's `LoginText.tsx` structure so the visual rhythm matches.
 */
export async function LoginText() {
  const t = await getTranslations("auth.login");
  return (
    <div className="flex w-full flex-col">
      <h2 className="text-2xl font-semibold leading-tight text-text-05">
        {t("title")}
      </h2>
      <p className="mt-1 text-sm text-text-03">{t("subtitle")}</p>
    </div>
  );
}
