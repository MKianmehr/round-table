"use client";

import { X } from "lucide-react";
import { useTranslations } from "next-intl";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { BrandLink } from "@/components/admin/brand-link";
import { IconButton } from "@/components/ui/icon-button";
import { ADMIN_NAV } from "@/lib/admin/routes";
import { cn } from "@/lib/utils/cn";

interface AdminSidebarProps {
  open: boolean;
  onClose: () => void;
}

/** Sidebar. Static on `md+`, off-canvas drawer on smaller viewports. */
export function AdminSidebar({ open, onClose }: AdminSidebarProps) {
  const pathname = usePathname();
  const t = useTranslations();

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-40 flex w-64 shrink-0 flex-col border-r border-border-01 bg-background-tint",
        "transition-transform duration-200 ease-out",
        open ? "translate-x-0 shadow-(--shadow-card)" : "-translate-x-full",
        "md:static md:w-56 md:translate-x-0 md:shadow-none",
      )}
    >
      <div className="flex h-14 items-center justify-between gap-2 border-b border-border-01 px-4">
        <BrandLink />
        <IconButton
          aria-label={t("admin.nav.closeMenu")}
          icon={X}
          size="sm"
          onClick={onClose}
          className="md:hidden"
        />
      </div>

      <nav className="flex flex-1 flex-col gap-0.5 p-3">
        {ADMIN_NAV.map((route) => {
          const Icon = route.icon;
          const isActive =
            pathname === route.path || pathname.startsWith(`${route.path}/`);
          return (
            <Link
              key={route.path}
              href={route.path}
              aria-current={isActive ? "page" : undefined}
              onClick={onClose}
              className={cn(
                "flex items-center gap-2 rounded-(--radius-control) px-3 py-2 text-sm transition",
                "focus:outline-none focus:ring-2 focus:ring-accent/30",
                isActive
                  ? "bg-accent text-accent-foreground"
                  : "text-text-03 hover:bg-background hover:text-text-05",
              )}
            >
              <Icon className="h-4 w-4" aria-hidden />
              <span>{t(route.sidebarKey)}</span>
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
