/**
 * Auth-related types shared between the API layer and the UI.
 * Mirrors the backend schemas in `backend/src/auth/schemas.py`.
 */

export type UserRole = "USER" | "ADMIN";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

/**
 * Shape returned by the `loginAction` Server Action, consumed by
 * `useActionState` on the client.
 *
 * - `fieldErrors`: per-field Zod validation errors rendered under each input.
 * - `error`: a top-level message (e.g. "Invalid email or password") from the API.
 * - `values`: last submitted values so the form can re-populate the email field
 *   after a failed attempt.
 */
export interface LoginState {
  fieldErrors?: {
    email?: string[];
    password?: string[];
  };
  error?: string;
  values?: {
    email?: string;
  };
}
