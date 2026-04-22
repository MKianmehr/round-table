"use client";

import { Plus, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { IconButton } from "@/components/ui/icon-button";
import { Input } from "@/components/ui/input";

interface ToolsFieldProps {
  name: string;
  id: string;
  initial?: string[];
  disabled?: boolean;
}

export function ToolsField({
  name,
  id,
  initial = [],
  disabled,
}: ToolsFieldProps) {
  const t = useTranslations("admin.agents");
  const [tools, setTools] = useState<string[]>(initial);
  const [draft, setDraft] = useState("");

  const addTool = () => {
    const value = draft.trim();
    if (!value) return;
    // Dedupe silently — re-adding an existing tool just clears the draft.
    if (tools.includes(value)) {
      setDraft("");
      return;
    }
    setTools([...tools, value]);
    setDraft("");
  };

  const removeTool = (idx: number) => {
    setTools(tools.filter((_, i) => i !== idx));
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <Input
          id={id}
          type="text"
          placeholder={t("toolsPlaceholder")}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              addTool();
            }
          }}
          disabled={disabled}
          maxLength={100}
        />
        <Button
          type="button"
          variant="secondary"
          onClick={addTool}
          disabled={disabled || draft.trim().length === 0}
          showArrow={false}
          block={false}
        >
          <Plus className="h-4 w-4" aria-hidden />
          {t("toolsAdd")}
        </Button>
      </div>

      {tools.length === 0 ? (
        <p className="text-xs text-text-03">{t("toolsEmpty")}</p>
      ) : (
        <ul className="flex flex-wrap gap-1.5">
          {tools.map((tool, idx) => (
            <li
              key={`${tool}-${idx}`}
              className="inline-flex items-center gap-1 rounded-full bg-background px-2.5 py-1 text-xs text-text-05 ring-1 ring-border-01"
            >
              <span className="truncate">{tool}</span>
              <IconButton
                aria-label={`${t("toolsRemove")} ${tool}`}
                icon={X}
                variant="ghost"
                size="sm"
                onClick={() => removeTool(idx)}
                disabled={disabled}
                className="-mr-1 h-5 w-5"
              />
              <input type="hidden" name={name} value={tool} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
