import { getRequestConfig } from "next-intl/server";

/**
 * Single-locale configuration. Called by next-intl on every server request
 * (Server Components, Server Actions, Route Handlers) to resolve the user's
 * locale and load their message bundle.
 *
 * Today we ship English only; to add another locale later:
 *   1. Drop `messages/<locale>.json` alongside en.json.
 *   2. Derive `locale` here from a cookie / header / user preference.
 *   3. No component code needs to change — the `t()` calls already key off
 *      this bundle.
 */
export default getRequestConfig(async () => {
  const locale = "en";
  return {
    locale,
    messages: (await import(`../../messages/${locale}.json`)).default,
  };
});
