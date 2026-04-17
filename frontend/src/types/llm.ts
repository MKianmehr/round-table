export interface LlmProviderDescriptor {
  name: string;
  display_name: string;
  api_key_placeholder: string;
  docs_url: string;
}

export interface LlmCredential {
  id: string;
  name: string;
  description: string | null;
  provider: string;
  user_id: string;
  created_at: string;
  updated_at: string;
}

export interface LlmCredentialCreate {
  name: string;
  description?: string | null;
  provider: string;
  api_key: string;
}

/**
 * Shape returned by the `createLlmCredentialAction` Server Action, consumed
 * by `useActionState` on the create form. Mirrors the `LoginState` pattern.
 */
export interface LlmCredentialFormState {
  fieldErrors?: {
    name?: string[];
    description?: string[];
    provider?: string[];
    api_key?: string[];
  };
  error?: string;
  values?: {
    name?: string;
    description?: string;
    provider?: string;
  };
}
