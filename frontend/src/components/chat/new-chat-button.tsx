import { Plus } from "lucide-react";
import Link from "next/link";
import { getTranslations } from "next-intl/server";

import { buttonClassName } from "@/components/ui/button-classes";
import { ROUTES } from "@/lib/config";

/** Primary-styled link to the empty chat route. Rendered in the sidebar. */
export async function NewChatButton() {
  const t = await getTranslations("chat");
  return (
    <Link href={ROUTES.chat} className={buttonClassName()}>
      <Plus className="h-4 w-4" aria-hidden />
      <span>{t("newChat")}</span>
    </Link>
  );
}
