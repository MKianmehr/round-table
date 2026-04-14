import { getTranslations } from "next-intl/server";

import { Button } from "@/components/ui/button";
import { Logo } from "@/components/ui/logo";

import { logoutAction } from "./actions";

/**
 * Placeholder home page — rendered after a successful login.
 * Replace with the real product UI once the chat surface ships.
 */
export default async function HomePage() {
  const t = await getTranslations("home");
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 bg-background p-6">
      <Logo size={56} />
      <div className="text-center">
        <h1 className="text-3xl font-semibold text-text-05">{t("title")}</h1>
        <p className="mt-2 text-sm text-text-03">{t("subtitle")}</p>
      </div>
      <form action={logoutAction}>
        <Button type="submit" showArrow={false} block={false}>
          {t("signOut")}
        </Button>
      </form>
    </main>
  );
}
