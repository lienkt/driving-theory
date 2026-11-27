import { data, type ShouldRevalidateFunctionArgs } from "react-router";

import { getI18n } from "~/i18n";
import { isLanguage, type Language } from "~/i18n/languages";

/** Loaders run at build time (ADR-003). An unknown language is a 404 page. */
export function requireLanguage(value: string | undefined): Language {
  if (!isLanguage(value)) {
    throw data(null, { status: 404 });
  }
  return value;
}

/** Unwrap an API result: 404 becomes a 404 page, any other failure stops the build. */
export function unwrap<T>(result: { data?: T; response: Response }, what: string): T {
  if (result.response.status === 404) {
    throw data(null, { status: 404 });
  }
  if (result.data === undefined) {
    throw new Error(`${what} failed with status ${String(result.response.status)}`);
  }
  return result.data;
}

/** "<page> – <site name>" in the page's language. */
export function pageTitle(lang: Language, title: string): string {
  return `${title} – ${getI18n(lang).t("app.name")}`;
}

/**
 * Reload a page's data when only the language changes (/en/x -> /fr/x). React Router
 * otherwise keeps the old content: only the /{lang} layout changed its params, so the
 * page route looked unchanged and showed English text under French menus.
 */
export function revalidateOnLanguageChange({
  currentParams,
  nextParams,
  defaultShouldRevalidate,
}: ShouldRevalidateFunctionArgs): boolean {
  return currentParams.lang !== nextParams.lang || defaultShouldRevalidate;
}
