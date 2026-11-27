import { useEffect } from "react";
import { useNavigate } from "react-router";

import { BrandLogo } from "~/components/Logo";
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
    <div className="flex min-h-screen flex-col">
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-6 px-4 py-10">
        <h1>
          <BrandLogo name={getI18n(DEFAULT_LANGUAGE).t("app.name")} />
        </h1>
        <ul className="flex flex-col gap-3">
          {LANGUAGES.map((lang) => {
            const { t } = getI18n(lang);
            return (
              <li key={lang} lang={lang}>
                <a
                  href={homePath(lang)}
                  hrefLang={lang}
                  className="flex min-h-14 items-center justify-between gap-4 tile px-5 py-3 text-ink no-underline"
                >
                  <span className="font-display text-lg font-bold">
                    {t(`languageNames.${lang}`)}
                  </span>
                  <span className="text-sm text-muted">{t("redirect.choose")}</span>
                </a>
              </li>
            );
          })}
        </ul>
      </main>
    </div>
  );
}
