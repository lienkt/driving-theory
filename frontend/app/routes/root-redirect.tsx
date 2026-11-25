import { useEffect } from "react";
import { useNavigate } from "react-router";

import { getI18n } from "~/i18n";
import { DEFAULT_LANGUAGE, LANGUAGES } from "~/i18n/languages";
import { pickLanguage } from "~/lib/browser-language";
import { homePath } from "~/lib/paths";

export function meta() {
  return [
    { title: getI18n(DEFAULT_LANGUAGE).t("app.name") },
    // Only a redirect: not in the sitemap, and search engines should index /{lang}.
    { name: "robots", content: "noindex, follow" },
  ];
}

function browserLanguages(): readonly string[] {
  return navigator.languages.length > 0 ? navigator.languages : [navigator.language];
}

/**
 * "/": a static host can't redirect on the server, so the browser picks the language
 * after load (D3). Plain links in every language work without JavaScript.
 */
export default function RootRedirect() {
  const navigate = useNavigate();

  useEffect(() => {
    void navigate(homePath(pickLanguage(browserLanguages())), { replace: true });
  }, [navigate]);

  return (
    <main className="mx-auto max-w-md p-6">
      <h1 className="text-2xl font-semibold">{getI18n(DEFAULT_LANGUAGE).t("app.name")}</h1>
      <ul className="mt-6 space-y-3">
        {LANGUAGES.map((lang) => {
          const { t } = getI18n(lang);
          return (
            <li key={lang} lang={lang}>
              <a href={homePath(lang)} hrefLang={lang} className="text-teal-800 underline">
                {t(`languageNames.${lang}`)}
              </a>
              <span className="ml-2 text-sm text-gray-600">{t("redirect.choose")}</span>
            </li>
          );
        })}
      </ul>
    </main>
  );
}
