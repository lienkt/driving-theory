import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";

import { LANGUAGES, type Language } from "~/i18n/languages";
import { switchLanguagePath } from "~/lib/paths";

import { useAddressHash } from "./useAnchorInAddress";

/** Top-right switcher: the same page in another language, via client-side navigation.
 * It keeps the "#…" in the address, so a lesson opens at the paragraph being read. */
export function LanguageSwitcher({ lang }: { lang: Language }) {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const hash = useAddressHash();

  return (
    <nav aria-label={t("nav.language")} className="flex-none">
      <ul className="flex gap-0.5 rounded-full border border-line/80 bg-chip/80 p-1">
        {LANGUAGES.map((code) => {
          const current = code === lang;
          return (
            <li key={code}>
              <Link
                to={`${switchLanguagePath(pathname, code)}${hash}`}
                hrefLang={code}
                lang={code}
                aria-label={t(`languageNames.${code}`)}
                aria-current={current ? "true" : undefined}
                className={`flex h-9 min-w-10 items-center justify-center rounded-full px-2.5 font-display text-sm font-bold uppercase no-underline transition-colors sm:min-w-11 ${
                  current
                    ? "bg-white text-sign-blue shadow-[0_1px_3px_rgb(16_24_40/0.15)]"
                    : "text-muted hover:text-ink"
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
