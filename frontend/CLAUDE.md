# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

## Commands

Run from `frontend/`:

```
npm run dev           # next dev — local dev server
npm run build         # next build — production build (also validates Server Actions)
npm run start         # serve the built app
npm run lint          # eslint .
npm run type-check    # tsc --noEmit
```

Docker dev (from repo root — backend, db, and frontend wired together):

```
docker compose up -d --build frontend    # rebuild after dep or mount-path changes
docker compose logs -f frontend
```

The compose frontend listens on host port `3001` (`FRONTEND_PORT` in `.env`); local `next dev` defaults to `3000`. The backend is always on `:8000`.

## Architecture

### Next.js 16 App Router, `src/`-first

- App code lives under `src/`; `app/` at the project root does **not** exist and must not be recreated.
- Path alias `@/*` → `./src/*` (see `tsconfig.json`).
- `src/proxy.ts` replaces the deprecated `middleware.ts` convention and must live next to `src/app/` (not at the project root).

### Auth is server-side only

JWT tokens from the FastAPI backend are **never** exposed to the browser JS bundle. The flow:

1. **Login form** (`src/app/auth/login/login-form.tsx`) is a Client Component using `useActionState(loginAction)`. It has no `fetch` or `axios` — React dispatches the Server Action.
2. **Server Action** (`src/app/auth/login/actions.ts`) validates input with Zod, calls the backend via `apiFetch`, and writes `rt_access` + `rt_refresh` as `httpOnly`, `SameSite=Lax`, `Secure` (prod) cookies via `src/lib/auth/cookies.ts`.
3. **`src/proxy.ts`** is the auth gate. Unauthenticated traffic to anything outside `/auth/*` is redirected to `/auth/login?next=<path>`. A request is considered "has session" when either cookie is present — the missing-access-but-have-refresh case falls through so the next `apiFetch` can refresh in-band.
4. **`src/lib/api/client.ts`** is the single server-only HTTP client. On a 401 it coalesces concurrent refreshes into one in-flight promise (the backend rotates refresh tokens — parallel refreshes would log the user out), retries the original call once, and on failure clears cookies. Expected `ApiError`s in the refresh path swallow to `false`; anything else (network, runtime) rethrows.
5. **Server Actions translate their own errors** via `getTranslations` — the client receives ready-to-render strings. Do not return translation *keys* from actions.

Do not reach for `localStorage` token storage or a client-side HTTP client. The constraints above are load-bearing for XSS resistance and for the refresh-race correctness guarantee.

### `apiFetch` contract

- Server-only (`"server-only"` import); it reads from `next/headers` cookies and will throw if imported into a Client Component.
- `body` is always JSON (`apiFetch` serializes it). If you need something else, change the client — do not add ad-hoc `fetch` calls elsewhere.
- Empty 2xx responses are treated as a contract violation and throw `ApiError`. All backend endpoints consumed today return a body; revisit the check if that changes.
- `redirect: "error"` — any 3xx throws loudly rather than surfacing as `!response.ok` with an empty detail.

### i18n via next-intl (single locale today)

- `messages/en.json` is the sole bundle; keys are namespaced by feature (`auth.login.*`, `home.*`, `common.*`).
- `src/i18n/request.ts` is wired via `createNextIntlPlugin("./src/i18n/request.ts")` in `next.config.ts`. To add another locale later, derive `locale` inside that file (cookie, header, user pref) — no component touches needed.
- **No hardcoded user-visible strings in components.** Server Components / Actions use `await getTranslations(namespace)`; Client Components use `useTranslations(namespace)`.
- Zod schemas that carry user-visible messages are **factory functions** (e.g. `buildLoginSchema(messages)` in `src/lib/auth/schemas.ts`), not module-level consts. Translations flow in per-request from the action that owns them. The factory takes a plain `{ ... }` messages interface, not a `t` function — keeps schema modules framework-agnostic.

### Styling — Tailwind v4 + design tokens

**Visual reference:** the Onyx web app — https://github.com/onyx-dot-app/onyx/tree/main/web. Their frontend standards (in `web/CLAUDE.md` over there) are the closest thing we have to a style bible; we adopt the relevant rules below. The vibe: **neutral, data-forward, premium** — graduated grey text rather than hard black-on-white, paper-thin shadows (lift, not drama), generous border-radius, one restrained accent. Accents convey meaning (status, highlights), they aren't decoration.

#### Hard rules (from Onyx, enforced here)

1. **No `dark:` Tailwind modifiers.** Ever, except for third-party logo art that can't follow the token system. Dark mode is handled exclusively by token re-definitions inside `prefers-color-scheme: dark` in `src/app/globals.css`. Components consume tokens (`bg-background-tint`, `text-text-05`); they never branch on theme. Writing `dark:bg-black` will produce visually broken pages because the inverse color is already mapped through the tokens.
2. **No raw Tailwind palette colors** (`bg-gray-100`, `text-blue-600`, `border-slate-200`, etc.). Only token classes resolved from CSS variables. If you need a color the tokens don't cover, **add a token first** in `globals.css` — don't sprinkle hex values.
3. **One icon library: `lucide-react`.** Don't mix in `react-icons`, `@phosphor-icons/react`, or others. (Onyx maintains its own `@opal/icons` set; we'll graduate to a custom set when the visual language demands it. Until then, lucide is the single source.)
4. **No raw `<button>`, `<input>`, `<textarea>`.** Always go through our primitives in `src/components/ui/` (`Button`, `Input`, `PasswordInput`, `FormField`). If a primitive is missing a feature, extend the primitive — don't reach around it.
5. **No naked text nodes for user-facing copy.** Wrap visible text in semantic elements (`<h1>`–`<h3>`, `<p>`, `<span>`) with token classes — and the copy itself comes from `next-intl`, never a literal string in JSX. (Onyx has a dedicated `<Text font="..." color="...">` primitive; we haven't built one yet — when the variants we hand-roll start to repeat, that's the cue to extract one.)
6. **Padding over margins.** Prefer `p-*` and `gap-*` to `m-*`. If you find yourself adding a wrapper `<div>` purely for spacing around a primitive, the primitive should grow a padding prop instead.

#### Token system

Mirrors Onyx's families with a deliberately smaller surface for our scope:

| Family | Tokens we ship | Onyx equivalent |
|---|---|---|
| Text | `text-01` (muted) · `text-03` (secondary) · `text-05` (strongest) | `text-01`..`text-05` |
| Background | `background` · `background-tint` | `background-neutral-*` · `background-tint-*` |
| Border | `border-01` · `border-02` | `border-01`..`border-05` |
| Accent | `accent` · `accent-hover` · `accent-foreground` | `theme-primary-*` |
| Status | `error` · `error-bg` · `success` | `status-{error,success,warning,info}-*` |
| Radius | `--radius-control` (0.5rem) · `--radius-card` (1rem) | `rounded-08` · `rounded-12` · `rounded-16` |
| Shadow | `--shadow-card` | `shadow-01`..`shadow-03` |

Mechanics: variables are declared under `:root` (and dark variants under `prefers-color-scheme: dark`) in `src/app/globals.css`, then re-exported via `@theme inline { --color-text-05: var(--text-05); ... }` so Tailwind utilities (`text-text-05`, `bg-accent`, `rounded-(--radius-card)`) resolve to them.

When you need something Onyx has but we don't (`text-04`, `border-03`, `status-warning-*`, additional radii) — **add the token**, don't inline a value. Keep names aligned with Onyx so a future merge of design systems is mechanical.

#### Typography discipline

Until we extract a `<Text>` primitive, use a short vocabulary directly:

- Heading-h2 → `text-2xl font-semibold text-text-05`
- Heading-h3 → `text-lg font-semibold text-text-05`
- Body (UI) → `text-sm text-text-05` (interactive) · `text-sm text-text-03` (secondary)
- Body muted → `text-xs text-text-03` or `text-xs text-text-01`

Don't compose ad-hoc `text-[15px] leading-[22px]`. If you need a new variant, decide whether to add it to the vocabulary above (and stick to it everywhere) or build the `<Text>` primitive.

#### Layout archetypes

Three so far:
- **Auth page** — centered card on full-viewport background (`AuthFlowContainer`, mirrors Onyx's).
- **App page** — header / sidebar + main content (not built yet; will follow Onyx's settings-layouts shape when we do).
- **Modal** — scrim + centered card (not built yet).

When a new page doesn't fit one of these, stop and ask whether it needs a new archetype or whether it's a variant of an existing one.

### Forms

- Native `<form action={serverAction}>` + `useActionState`. No Formik, no react-hook-form.
- `<FormField>` wraps label + control + error message; the control passes `aria-describedby` manually (the wrapper doesn't clone children).
- Validation lives server-side in the action; client-side `required`/`type=email` is UX polish, not the source of truth.

## Code conventions

Adopted from Onyx's frontend standards; tightened to our scope:

- **Absolute imports via `@/…`.** Never write relative paths that climb more than one level (`../../lib/...`). The `@/*` alias points at `src/`.
- **Regular `function` declarations for React components**, not `const MyComponent = () =>`. Easier to read, easier to stack-trace. (`forwardRef` components are the one exception — the callback form is unavoidable.)
- **Props interfaces co-located with the component.** `interface FooProps { … }` right above `export function Foo(…)` in the same file. Non-prop shared types (User, TokenResponse, etc.) go in `src/types/`.
- **One hook per file in `src/hooks/`** when we grow a hooks layer. Directory doesn't exist yet — create it on first real hook, not speculatively.
- **Size-variant defaults are `"md"`.** If a primitive ever grows `size="sm" | "md" | "lg"`, default to `md`. Consistent defaults keep call sites quiet.
- **Data fetching: Server Components and Server Actions first.** Client-side fetching is rare in our setup today because auth runs server-side. If/when we add client fetching, prefer SWR over ad-hoc `useEffect + fetch` so loading/error states are handled uniformly.

## Backend contract (consumed by this frontend)

Endpoints under `http://<INTERNAL_API_URL>/api/v1`:

- `POST /auth/login` — `{ email, password }` → `TokenResponse`
- `POST /auth/refresh` — `{ refresh_token }` → `TokenResponse`
- `GET /users/me` — requires Bearer access token → `User` *(helper defined but not yet consumed)*

`INTERNAL_API_URL` is server-only and takes precedence over `NEXT_PUBLIC_API_URL`. In docker compose it's pinned to `http://backend:8000`; locally it falls back to `NEXT_PUBLIC_API_URL`. Never inline the URL in a component — go through `@/lib/config`.

## Gotchas

- **Adding a deferred `app/` folder back at the project root breaks routing**: Next.js will pick it up in addition to `src/app/`. Keep routing in `src/app/` only.
- **`proxy.ts` placement matters**: it must live at `src/proxy.ts` (next to `src/app/`). A root-level `proxy.ts` is silently ignored when `src/` is in use.
- **Docker rebuild after deps change**: `docker compose up` without `--build` reuses the old image. If you add a dependency or change watch paths in `compose.yaml`, run `docker compose up -d --build frontend`.
- **Turbopack "multiple lockfiles" warning**: a second `package-lock.json` higher in the filesystem triggers this. Harmless for our setup.
