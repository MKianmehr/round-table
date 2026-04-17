"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";

import { Logo } from "@/components/ui/logo";
import { ROUTES } from "@/lib/config";
import { cn } from "@/lib/utils/cn";

interface BrandLinkProps {
  logoSize?: number;
  className?: string;
}

/** Logo + wordmark + link to home, used by the mobile top bar and the
 *  sidebar header. Single source of truth so size/label tweaks land once. */
export function BrandLink({ logoSize = 24, className }: BrandLinkProps) {
  const t = useTranslations("admin.nav");
  return (
    <Link
      href={ROUTES.home}
      className={cn(
        "flex items-center gap-2 rounded-(--radius-control) focus:outline-none focus:ring-2 focus:ring-accent/30",
        className,
      )}
    >
      <Logo size={logoSize} />
      <span className="text-sm font-semibold text-text-05">{t("brand")}</span>
    </Link>
  );
}
