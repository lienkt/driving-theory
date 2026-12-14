/** Supported languages. The URL prefix /{lang}/ uses exactly these codes (ADR-001). */
export const LANGUAGES = ["en", "fr", "nl", "vi"] as const;

export type Language = (typeof LANGUAGES)[number];

export const DEFAULT_LANGUAGE: Language = "en";

export function isLanguage(value: string | undefined): value is Language {
  return value !== undefined && (LANGUAGES as readonly string[]).includes(value);
}
