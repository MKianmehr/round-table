"use client";

import { Menu } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { AdminSidebar } from "@/components/admin/admin-sidebar";
import { BrandLink } from "@/components/admin/brand-link";
import { IconButton } from "@/components/ui/icon-button";

interface AdminShellProps {
  children: React.ReactNode;
}

/** Dashboard shell. On `md+` the sidebar is a static flex item; below `md`
 *  it becomes an off-canvas drawer driven from a top bar. ESC closes the
 *  drawer; the main content is `inert` while the drawer is open so keyboard
 *  focus can't escape into hidden content. */
export function AdminShell({ children }: AdminShellProps) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const t = useTranslations("admin.nav");
  const closeDrawer = () => setDrawerOpen(false);

  useEffect(() => {
    if (!drawerOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawerOpen(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  return (
    <div className="flex min-h-screen bg-background">
      <header className="fixed inset-x-0 top-0 z-40 flex h-14 items-center border-b border-border-01 bg-background-tint px-4 md:hidden">
        <IconButton
          aria-label={t("openMenu")}
          icon={Menu}
          onClick={() => setDrawerOpen(true)}
        />
        <BrandLink
          logoSize={22}
          className="absolute left-1/2 -translate-x-1/2"
        />
      </header>

      {drawerOpen ? (
        <div
          className="fixed inset-0 z-30 bg-foreground/40 md:hidden"
          onClick={closeDrawer}
          aria-hidden
        />
      ) : null}

      <AdminSidebar open={drawerOpen} onClose={closeDrawer} />

      <main
        className="flex min-w-0 flex-1 flex-col overflow-y-auto pt-14 md:pt-0"
        inert={drawerOpen}
      >
        <div className="mx-auto flex w-full max-w-5xl flex-col gap-8 px-4 py-6 md:px-8 md:py-10">
          {children}
        </div>
      </main>
    </div>
  );
}
