import { Bot, Cpu, MessageCircle, type LucideIcon } from "lucide-react";

/**
 * Onyx-inspired route table: a single source of truth for every
 * dashboard-area (`/admin/*`) route — its path, icon, and i18n keys.
 * The sidebar reads from `ADMIN_NAV`; pages read path/titleKey as needed.
 *
 * Note: despite the `/admin/` URL prefix (kept for Onyx parity), these
 * routes are reachable by every authenticated user. The `role` field on
 * `User` is not checked here — configs are per-user at the DB layer.
 */

export interface AdminRoute {
  path: string;
  icon: LucideIcon;
  titleKey: string;
  sidebarKey: string;
}

export const ADMIN_ROUTES = {
  CHAT: {
    path: "/app/chat",
    icon: MessageCircle,
    titleKey: "chat.title",
    sidebarKey: "admin.nav.chat",
  },
  AGENTS: {
    path: "/admin/agents",
    icon: Bot,
    titleKey: "admin.agents.title",
    sidebarKey: "admin.nav.agents",
  },
  LLM_MODELS: {
    path: "/admin/configuration/llm",
    icon: Cpu,
    titleKey: "admin.llm.title",
    sidebarKey: "admin.nav.llm",
  },
} as const satisfies Record<string, AdminRoute>;

export const ADMIN_NAV: readonly AdminRoute[] = [
  ADMIN_ROUTES.CHAT,
  ADMIN_ROUTES.AGENTS,
  ADMIN_ROUTES.LLM_MODELS,
];

/** Fallback landing page for `/admin`. */
export const ADMIN_DEFAULT_PATH = ADMIN_ROUTES.LLM_MODELS.path;
