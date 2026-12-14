import i18next, { type i18n } from "i18next";
import { initReactI18next } from "react-i18next";

import { DEFAULT_LANGUAGE, LANGUAGES, type Language } from "./languages";
import en from "./locales/en.json";
import fr from "./locales/fr.json";
import nl from "./locales/nl.json";
import vi from "./locales/vi.json";

export const resources = {
  en: { translation: en },
  fr: { translation: fr },
  nl: { translation: nl },
  vi: { translation: vi },
} as const;

const instances = new Map<Language, i18n>();

/**
 * One i18next instance per language, initialised synchronously from the bundled files.
 * Separate instances keep pre-rendering several languages in one build process safe,
 * and switching language is just a different instance (no loading step).
 */
export function getI18n(lang: Language): i18n {
  const existing = instances.get(lang);
  if (existing) return existing;

  const instance = i18next.createInstance();
  void instance.use(initReactI18next).init({
    resources,
    lng: lang,
    fallbackLng: DEFAULT_LANGUAGE,
    supportedLngs: LANGUAGES,
    interpolation: { escapeValue: false }, // React already escapes output
    initAsync: false,
  });
  instances.set(lang, instance);
  return instance;
}
