"use client";

import { Plus, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { IconButton } from "@/components/ui/icon-button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { STARTER_MESSAGE_FIELDS } from "@/lib/agents/form-data";
import type { StarterMessage } from "@/types/agent";

interface StarterMessagesFieldProps {
  initial?: StarterMessage[];
  disabled?: boolean;
}

/**
 * Repeater that emits two parallel sequences of hidden-named inputs (see
 * `STARTER_MESSAGE_FIELDS`) so FormData.getAll returns them in matching
 * order on the server for zipping.
 */
export function StarterMessagesField({
  initial = [],
  disabled,
}: StarterMessagesFieldProps) {
  const t = useTranslations("admin.agents");
  const [rows, setRows] = useState<StarterMessage[]>(initial);

  const addRow = () => setRows([...rows, { name: "", message: "" }]);

  const removeRow = (idx: number) =>
    setRows(rows.filter((_, i) => i !== idx));

  const updateRow = (
    idx: number,
    key: keyof StarterMessage,
    value: string,
  ) => {
    setRows(
      rows.map((row, i) => (i === idx ? { ...row, [key]: value } : row)),
    );
  };

  return (
    <div className="flex flex-col gap-3">
      {rows.length === 0 ? (
        <p className="text-xs text-text-03">{t("starterMessagesEmpty")}</p>
      ) : (
        <ul className="flex flex-col gap-3">
          {rows.map((row, idx) => (
            <li
              key={idx}
              className="flex flex-col gap-2 rounded-(--radius-control) border border-border-01 bg-background p-3"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="text-xs font-semibold text-text-03">
                  #{idx + 1}
                </span>
                <IconButton
                  aria-label={t("starterMessagesRemove")}
                  icon={X}
                  variant="danger"
                  size="sm"
                  onClick={() => removeRow(idx)}
                  disabled={disabled}
                />
              </div>

              <label className="flex flex-col gap-1">
                <span className="text-xs font-medium text-text-05">
                  {t("starterMessageName")}
                </span>
                <Input
                  name={STARTER_MESSAGE_FIELDS.name}
                  value={row.name}
                  onChange={(event) =>
                    updateRow(idx, "name", event.target.value)
                  }
                  placeholder={t("starterMessageNamePlaceholder")}
                  disabled={disabled}
                  maxLength={100}
                />
              </label>

              <label className="flex flex-col gap-1">
                <span className="text-xs font-medium text-text-05">
                  {t("starterMessageMessage")}
                </span>
                <Textarea
                  name={STARTER_MESSAGE_FIELDS.message}
                  value={row.message}
                  onChange={(event) =>
                    updateRow(idx, "message", event.target.value)
                  }
                  placeholder={t("starterMessageMessagePlaceholder")}
                  disabled={disabled}
                  maxLength={2000}
                  rows={2}
                />
              </label>
            </li>
          ))}
        </ul>
      )}

      <div>
        <Button
          type="button"
          variant="secondary"
          onClick={addRow}
          disabled={disabled}
          showArrow={false}
          block={false}
        >
          <Plus className="h-4 w-4" aria-hidden />
          {t("starterMessagesAdd")}
        </Button>
      </div>
    </div>
  );
}
