import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";

import { LANGUAGES, type Language } from "~/i18n/languages";
import { switchLanguagePath } from "~/lib/paths";

/** Top-right switcher: the same page in another language, via client-side navigation. */
export function LanguageSwitcher({ lang }: { lang: Language }) {
  const { t } = useTranslation();
  const { pathname } = useLocation();

  return (
    <nav aria-label={t("nav.language")} className="flex-none">
      <ul className="flex gap-0.5 rounded-xl bg-chip p-[3px]">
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
                className={`flex h-[38px] min-w-[38px] items-center justify-center rounded-lg px-2 font-display text-sm font-bold uppercase no-underline sm:min-w-11 ${
                  current ? "bg-sign-blue text-white" : "text-ink-soft hover:bg-white"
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
