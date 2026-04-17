"use client";

import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { useActionState, useState } from "react";

import { Button } from "@/components/ui/button";
import { buttonClassName } from "@/components/ui/button-classes";
import { ErrorAlert } from "@/components/ui/error-alert";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ROUTES } from "@/lib/config";
import type {
  LlmCredentialFormState,
  LlmProviderDescriptor,
} from "@/types/llm";

import { createLlmCredentialAction } from "./actions";

interface CreateFormProps {
  providers: LlmProviderDescriptor[];
  initialProvider: LlmProviderDescriptor;
}

export function CreateForm({ providers, initialProvider }: CreateFormProps) {
  const t = useTranslations("admin.llm");
  const [state, formAction, pending] = useActionState(
    createLlmCredentialAction,
    {} as LlmCredentialFormState,
  );

  const [selectedProviderName, setSelectedProviderName] = useState(
    state.values?.provider ?? initialProvider.name,
  );
  const selectedProvider =
    providers.find((p) => p.name === selectedProviderName) ?? initialProvider;

  return (
    <form action={formAction} className="flex flex-col gap-5" noValidate>
      {state.error ? <ErrorAlert>{state.error}</ErrorAlert> : null}

      <FormField
        label={t("nameLabel")}
        htmlFor="name"
        error={state.fieldErrors?.name?.[0]}
      >
        <Input
          id="name"
          name="name"
          placeholder={t("namePlaceholder")}
          defaultValue={state.values?.name}
          invalid={Boolean(state.fieldErrors?.name)}
          disabled={pending}
          maxLength={100}
        />
      </FormField>

      <FormField
        label={t("descriptionLabel")}
        htmlFor="description"
        error={state.fieldErrors?.description?.[0]}
      >
        <Textarea
          id="description"
          name="description"
          placeholder={t("descriptionPlaceholder")}
          defaultValue={state.values?.description}
          invalid={Boolean(state.fieldErrors?.description)}
          disabled={pending}
          maxLength={500}
        />
      </FormField>

      <FormField
        label={t("providerLabel")}
        htmlFor="provider"
        error={state.fieldErrors?.provider?.[0]}
      >
        <Select
          id="provider"
          name="provider"
          value={selectedProviderName}
          onChange={(e) => setSelectedProviderName(e.target.value)}
          invalid={Boolean(state.fieldErrors?.provider)}
          disabled={pending}
        >
          {providers.map((p) => (
            <option key={p.name} value={p.name}>
              {p.display_name}
            </option>
          ))}
        </Select>
      </FormField>

      <FormField
        label={t("apiKeyLabel")}
        htmlFor="api_key"
        error={state.fieldErrors?.api_key?.[0]}
      >
        <PasswordInput
          id="api_key"
          name="api_key"
          placeholder={selectedProvider.api_key_placeholder}
          invalid={Boolean(state.fieldErrors?.api_key)}
          disabled={pending}
          autoComplete="off"
        />
        <a
          href={selectedProvider.docs_url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-1 inline-flex items-center gap-1 text-xs text-text-03 underline-offset-2 hover:text-text-05 hover:underline"
        >
          <ExternalLink className="h-3 w-3" aria-hidden />
          {t("apiKeyDocsLink", { provider: selectedProvider.display_name })}
        </a>
      </FormField>

      <div className="mt-2 flex items-center justify-end gap-2">
        <Link
          href={ROUTES.adminLlmCredentials}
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
