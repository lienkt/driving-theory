import { DEFAULT_LANGUAGE, isLanguage, type Language } from "~/i18n/languages";

/**
 * The first supported language in the browser's preference list ("fr-BE" counts as
 * "fr"), else English (D3). A remembered choice is open question 6.
 */
export function pickLanguage(preferred: readonly string[]): Language {
  for (const tag of preferred) {
    const primary = tag.toLowerCase().split("-")[0];
    if (isLanguage(primary)) return primary;
  }
  return DEFAULT_LANGUAGE;
}
