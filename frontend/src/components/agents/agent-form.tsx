"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { useActionState } from "react";

import { StarterMessagesField } from "@/components/agents/starter-messages-field";
import { ToolsField } from "@/components/agents/tools-field";
import { Button } from "@/components/ui/button";
import { buttonClassName } from "@/components/ui/button-classes";
import { Checkbox } from "@/components/ui/checkbox";
import { ErrorAlert } from "@/components/ui/error-alert";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { RecoveredValues } from "@/lib/agents/form-data";
import { ROUTES } from "@/lib/config";
import type { AgentFormState } from "@/types/agent";
import type { LlmCredential } from "@/types/llm";

interface AgentFormProps {
  credentials: LlmCredential[];
  initialValues: RecoveredValues;
  action: (
    previous: AgentFormState,
    formData: FormData,
  ) => Promise<AgentFormState>;
}

export function AgentForm({
  credentials,
  initialValues,
  action,
}: AgentFormProps) {
  const t = useTranslations("admin.agents");
  const [state, formAction, pending] = useActionState(
    action,
    {} as AgentFormState,
  );

  const values = state.values ?? initialValues;
  const fieldErrors = state.fieldErrors;

  return (
    <form action={formAction} className="flex flex-col gap-5" noValidate>
      {state.error ? <ErrorAlert>{state.error}</ErrorAlert> : null}

      <FormField
        label={t("nameLabel")}
        htmlFor="name"
        error={fieldErrors?.name?.[0]}
      >
        <Input
          id="name"
          name="name"
          placeholder={t("namePlaceholder")}
          defaultValue={values.name}
          invalid={Boolean(fieldErrors?.name)}
          disabled={pending}
          maxLength={100}
          required
        />
      </FormField>

      <FormField
        label={t("descriptionLabel")}
        htmlFor="description"
        error={fieldErrors?.description?.[0]}
      >
        <Textarea
          id="description"
          name="description"
          placeholder={t("descriptionPlaceholder")}
          defaultValue={values.description}
          invalid={Boolean(fieldErrors?.description)}
          disabled={pending}
          maxLength={500}
          rows={2}
        />
      </FormField>

      <FormField
        label={t("iconLabel")}
        htmlFor="icon"
        error={fieldErrors?.icon?.[0]}
      >
        <Input
          id="icon"
          name="icon"
          placeholder={t("iconPlaceholder")}
          defaultValue={values.icon}
          invalid={Boolean(fieldErrors?.icon)}
          disabled={pending}
          maxLength={50}
        />
        <p className="mt-1 text-xs text-text-03">{t("iconHelp")}</p>
      </FormField>

      <FormField
        label={t("systemPromptLabel")}
        htmlFor="system_prompt"
        error={fieldErrors?.system_prompt?.[0]}
      >
        <Textarea
          id="system_prompt"
          name="system_prompt"
          placeholder={t("systemPromptPlaceholder")}
          defaultValue={values.system_prompt}
          invalid={Boolean(fieldErrors?.system_prompt)}
          disabled={pending}
          rows={5}
          required
        />
      </FormField>

      <FormField
        label={t("modelNameLabel")}
        htmlFor="model_name"
        error={fieldErrors?.model_name?.[0]}
      >
        <Input
          id="model_name"
          name="model_name"
          placeholder={t("modelNamePlaceholder")}
          defaultValue={values.model_name}
          invalid={Boolean(fieldErrors?.model_name)}
          disabled={pending}
          maxLength={100}
          required
        />
      </FormField>

      <FormField
        label={t("credentialLabel")}
        htmlFor="llm_credential_id"
        error={fieldErrors?.llm_credential_id?.[0]}
      >
        <Select
          id="llm_credential_id"
          name="llm_credential_id"
          defaultValue={values.llm_credential_id}
          invalid={Boolean(fieldErrors?.llm_credential_id)}
          disabled={pending}
          required
        >
          {credentials.map((credential) => (
            <option key={credential.id} value={credential.id}>
              {credential.name} ({credential.provider})
            </option>
          ))}
        </Select>
        <p className="mt-1 text-xs text-text-03">{t("credentialHelp")}</p>
      </FormField>

      <FormField
        label={t("toolsLabel")}
        htmlFor="tools"
        error={fieldErrors?.tools?.[0]}
      >
        <ToolsField
          id="tools"
          name="tools"
          initial={values.tools}
          disabled={pending}
        />
      </FormField>

      <FormField
        label={t("starterMessagesLabel")}
        htmlFor="starter_messages"
        error={fieldErrors?.starter_messages?.[0]}
      >
        <StarterMessagesField
          initial={values.starter_messages}
          disabled={pending}
        />
      </FormField>

      <FormField
        label={t("modelSettingsLabel")}
        htmlFor="model_settings"
        error={fieldErrors?.model_settings?.[0]}
      >
        <Textarea
          id="model_settings"
          name="model_settings"
          placeholder={t("modelSettingsPlaceholder")}
          defaultValue={values.model_settings}
          invalid={Boolean(fieldErrors?.model_settings)}
          disabled={pending}
          rows={4}
          spellCheck={false}
          className="font-mono text-xs"
        />
        <p className="mt-1 text-xs text-text-03">{t("modelSettingsHelp")}</p>
      </FormField>

      <div className="flex flex-col gap-3 rounded-(--radius-control) border border-border-01 bg-background p-4">
        <Checkbox
          id="is_active"
          name="is_active"
          value="1"
          defaultChecked={values.is_active}
          disabled={pending}
          label={t("isActiveLabel")}
          help={t("isActiveHelp")}
        />
        <Checkbox
          id="is_public"
          name="is_public"
          value="1"
          defaultChecked={values.is_public}
          disabled={pending}
          label={t("isPublicLabel")}
          help={t("isPublicHelp")}
        />
      </div>

      <div className="mt-2 flex items-center justify-end gap-2">
        <Link
          href={ROUTES.adminAgents}
          className={buttonClassName("secondary")}
        >
          {t("cancel")}
        </Link>
        <Button type="submit" pending={pending} showArrow={false} block={false}>
          {t("save")}
        </Button>
      </div>
    </form>
  );
}
