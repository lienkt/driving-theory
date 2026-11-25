import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";

import { LANGUAGES, type Language } from "~/i18n/languages";
import { switchLanguagePath } from "~/lib/paths";

/** Top-right switcher: the same page in another language, via client-side navigation. */
export function LanguageSwitcher({ lang }: { lang: Language }) {
  const { t } = useTranslation();
  const { pathname } = useLocation();

  return (
    <nav aria-label={t("nav.language")}>
      <ul className="flex gap-1">
        {LANGUAGES.map((code) => {
          const current = code === lang;
          return (
            <li key={code}>
              <Link
                to={switchLanguagePath(pathname, code)}
                hrefLang={code}
                lang={code}
                aria-label={t(`languageNames.${code}`)}
                aria-current={current ? "true" : undefined}
                className={`rounded px-2 py-1 text-sm font-medium uppercase ${
                  current ? "bg-teal-700 text-white" : "text-gray-700 hover:bg-gray-100"
                }`}
              >
                {code}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
