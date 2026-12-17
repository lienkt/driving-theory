import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { Language } from "~/i18n/languages";

type LegalLanguage = "fr" | "nl";

/** The full official 1975 text in a frame, in French or Dutch (the official-text page). */
export function FullLawText({ appLanguage }: { appLanguage: Language }) {
  const { t } = useTranslation();
  // The official text exists in French and Dutch only: Dutch pages show the Dutch text,
  // French and English pages the French one. Switching the site language switches it
  // too (state adjusted while rendering); the buttons still let the reader compare.
  const pageDefault: LegalLanguage = appLanguage === "nl" ? "nl" : "fr";
  const [legalLanguage, setLegalLanguage] = useState<LegalLanguage>(pageDefault);
  const [seenLanguage, setSeenLanguage] = useState(appLanguage);
  if (appLanguage !== seenLanguage) {
    setSeenLanguage(appLanguage);
    setLegalLanguage(pageDefault);
  }

  return (
    <div className="flex flex-col">
      <div className="flex flex-wrap gap-2" aria-label={t("lesson.fullLawLanguageLabel")}>
        {(["fr", "nl"] as const).map((language) => (
          <button
            key={language}
            type="button"
            aria-pressed={legalLanguage === language}
            onClick={() => {
              setLegalLanguage(language);
            }}
            className={`rounded-lg border px-4 py-2 text-sm font-semibold transition-colors ${
              legalLanguage === language
                ? "border-sign-blue bg-sign-blue text-white"
                : "border-line bg-white text-ink hover:bg-surface"
            }`}
          >
            {t(`languageNames.${language}`)}
          </button>
        ))}
      </div>
      <iframe
        key={legalLanguage}
        title={t("lesson.fullLawFrameTitle", {
          language: t(`languageNames.${legalLanguage}`),
        })}
        src={`/law/code-1975/official-${legalLanguage}.html`}
        loading="lazy"
        sandbox="allow-same-origin"
        className="mt-4 h-[75vh] min-h-[32rem] w-full rounded-xl border border-line bg-white"
      />
    </div>
  );
}
