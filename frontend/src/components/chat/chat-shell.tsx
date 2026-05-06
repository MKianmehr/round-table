"use client";

import { Menu } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { BrandLink } from "@/components/admin/brand-link";
import { IconButton } from "@/components/ui/icon-button";

interface ChatShellProps {
  sidebar: React.ReactNode;
  children: React.ReactNode;
}

/**
 * Layout for the chat surface. Mirrors `AdminShell`'s drawer mechanics
 * (fixed mobile header + off-canvas sidebar; static sidebar on `md+`) but
 * the main column is a full-height conversation — no scroll wrapper around
 * it, since `MessageList` owns its own overflow and the input is pinned to
 * the bottom.
 */
export function ChatShell({ sidebar, children }: ChatShellProps) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const t = useTranslations("admin.nav");

  useEffect(() => {
    if (!drawerOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawerOpen(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  const closeDrawer = () => setDrawerOpen(false);

  return (
    <div className="flex h-screen bg-background">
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

      <ChatSidebarWrapper open={drawerOpen} onClose={closeDrawer}>
        {sidebar}
      </ChatSidebarWrapper>

      <main
        className="flex min-w-0 flex-1 flex-col pt-14 md:pt-0"
        inert={drawerOpen}
      >
        {children}
      </main>
    </div>
  );
}

interface ChatSidebarWrapperProps {
  open: boolean;
  onClose: () => void;
  children: React.ReactNode;
}

function ChatSidebarWrapper({
  open,
  onClose,
  children,
}: ChatSidebarWrapperProps) {
  return (
    <aside
      className={
        "fixed inset-y-0 left-0 z-40 flex w-72 shrink-0 flex-col border-r border-border-01 bg-background-tint " +
        "transition-transform duration-200 ease-out " +
        (open
          ? "translate-x-0 shadow-(--shadow-card) "
          : "-translate-x-full ") +
        "md:static md:w-64 md:translate-x-0 md:shadow-none"
      }
      onClick={(event) => {
        // Close mobile drawer when user taps a link inside. Desktop is
        // unaffected because the drawer is always "open" there.
        if (!open) return;
        const target = event.target as HTMLElement | null;
        if (target?.closest("a")) onClose();
      }}
    >
      {children}
    </aside>
  );
}
