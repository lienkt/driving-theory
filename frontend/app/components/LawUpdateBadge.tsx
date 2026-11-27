import { useTranslation } from "react-i18next";

import type { Language } from "~/i18n/languages";
import { formatLawDate, LAW_SOURCE } from "~/lib/law-source";

/**
 * A small green pill with a pulsing dot: how recent the law text is, linking to Justel
 * (French text on fr and en pages, Dutch on nl pages).
 */
export function LawUpdateBadge({ lang, className = "" }: { lang: Language; className?: string }) {
  const { t } = useTranslation();
  const date = formatLawDate(LAW_SOURCE.consolidatedOn, lang);
  const checked = formatLawDate(LAW_SOURCE.checkedOn, lang);
  return (
    <a
      href={lang === "nl" ? LAW_SOURCE.url.nl : LAW_SOURCE.url.fr}
      target="_blank"
      rel="noreferrer"
      hrefLang={lang === "nl" ? "nl" : "fr"}
      title={t("lawUpdate.title", { date, checked })}
      className={`inline-flex w-fit items-center gap-2 rounded-full border border-go/25 bg-go-tint px-3 py-1 text-sm font-semibold text-go no-underline transition-colors hover:border-go/50 ${className}`}
    >
      <span aria-hidden="true" className="relative flex size-2.5">
        <span className="absolute inline-flex size-full animate-ping rounded-full bg-go/50 motion-reduce:animate-none" />
        <span className="relative inline-flex size-2.5 rounded-full bg-go" />
      </span>
      {t("lawUpdate.badge", { date })}
    </a>
  );
}
