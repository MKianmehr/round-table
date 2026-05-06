"use client";

import { Check, Plus, Search, X } from "lucide-react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";

import { AgentAvatar } from "@/components/chat/agent-avatar";
import { IconButton } from "@/components/ui/icon-button";
import { Popover } from "@/components/ui/popover";
import { ROUTES } from "@/lib/config";
import { cn } from "@/lib/utils/cn";
import type { Agent } from "@/types/agent";

interface AgentSelectorProps {
  agents: Agent[];
  selectedIds: string[];
  onChange: (ids: string[]) => void;
  disabled?: boolean;
}

/**
 * Horizontal row of selected-agent pills with a "+" popover for adding
 * more. Follows Onyx's `ModelSelector` layout (pills + add button) with
 * multi-select and live search. When the user has no agents at all, the
 * popover links out to `/admin/agents`.
 */
export function AgentSelector({
  agents,
  selectedIds,
  onChange,
  disabled,
}: AgentSelectorProps) {
  const t = useTranslations("chat.agentSelector");
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  const agentsById = useMemo(
    () => new Map(agents.map((a) => [a.id, a])),
    [agents],
  );

  const selected = selectedIds
    .map((id) => agentsById.get(id))
    .filter((a): a is Agent => Boolean(a));

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (q.length === 0) return agents;
    return agents.filter((a) =>
      `${a.name} ${a.description ?? ""}`.toLowerCase().includes(q),
    );
  }, [agents, query]);

  const toggle = (id: string) => {
    if (selectedIds.includes(id)) {
      onChange(selectedIds.filter((x) => x !== id));
    } else {
      onChange([...selectedIds, id]);
    }
  };

  const remove = (id: string) => {
    onChange(selectedIds.filter((x) => x !== id));
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      {selected.map((agent) => (
        <AgentPill
          key={agent.id}
          agent={agent}
          onRemove={() => remove(agent.id)}
          disabled={disabled}
        />
      ))}

      <Popover
        open={open}
        onOpenChange={setOpen}
        aria-label={t("addAgent")}
        side="top"
        align="start"
        panelClassName="w-72 max-w-[calc(100vw-2rem)]"
        trigger={
          <IconButton
            aria-label={t("addAgent")}
            icon={Plus}
            size="sm"
            onClick={() => setOpen((prev) => !prev)}
            disabled={disabled}
            aria-expanded={open}
          />
        }
      >
        <div className="flex flex-col gap-2 p-1">
          {agents.length > 0 ? (
            <label className="flex items-center gap-2 rounded-(--radius-control) border border-border-01 bg-background px-2 py-1.5">
              <Search
                className="h-3.5 w-3.5 text-text-01"
                aria-hidden
              />
              <input
                type="text"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder={t("searchPlaceholder")}
                className="flex-1 bg-transparent text-sm text-text-05 outline-none placeholder:text-text-01"
                aria-label={t("searchPlaceholder")}
              />
            </label>
          ) : null}

          <div className="flex max-h-64 flex-col overflow-y-auto">
            {filtered.length === 0 ? (
              <p className="px-2 py-3 text-xs text-text-03">{t("empty")}</p>
            ) : (
              filtered.map((agent) => {
                const isSelected = selectedIds.includes(agent.id);
                return (
                  <button
                    key={agent.id}
                    type="button"
                    onClick={() => toggle(agent.id)}
                    aria-pressed={isSelected}
                    className={cn(
                      "flex items-center gap-2 rounded-(--radius-control) px-2 py-1.5 text-left transition",
                      "hover:bg-background focus:outline-none focus:ring-2 focus:ring-accent/30",
                      isSelected && "bg-background",
                    )}
                  >
                    <AgentAvatar
                      name={agent.name}
                      icon={agent.icon}
                      size="sm"
                    />
                    <span className="flex min-w-0 flex-1 flex-col">
                      <span className="truncate text-sm font-medium text-text-05">
                        {agent.name}
                      </span>
                      {agent.description ? (
                        <span className="truncate text-xs text-text-03">
                          {agent.description}
                        </span>
                      ) : null}
                    </span>
                    {isSelected ? (
                      <Check
                        className="h-4 w-4 shrink-0 text-accent"
                        aria-hidden
                      />
                    ) : null}
                  </button>
                );
              })
            )}
          </div>

          <Link
            href={ROUTES.adminAgents}
            className="rounded-(--radius-control) px-2 py-1.5 text-xs text-text-03 transition hover:bg-background hover:text-text-05"
          >
            {t("manageLink")}
          </Link>
        </div>
      </Popover>
    </div>
  );
}

interface AgentPillProps {
  agent: Agent;
  onRemove: () => void;
  disabled?: boolean;
}

function AgentPill({ agent, onRemove, disabled }: AgentPillProps) {
  const t = useTranslations("chat.agentSelector");
  return (
    <span className="inline-flex max-w-full items-center gap-1.5 rounded-full border border-border-01 bg-background py-0.5 pl-0.5 pr-1 text-xs text-text-05">
      <AgentAvatar name={agent.name} icon={agent.icon} size="xs" />
      <span className="max-w-[8rem] truncate font-medium">{agent.name}</span>
      <IconButton
        aria-label={`${t("removeAgent")} ${agent.name}`}
        icon={X}
        size="sm"
        onClick={onRemove}
        disabled={disabled}
        className="h-5 w-5"
      />
    </span>
  );
}
