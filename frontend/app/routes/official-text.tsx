import { useTranslation } from "react-i18next";

import { FullLawText } from "~/components/FullLawText";
import { LawUpdateBadge } from "~/components/LawUpdateBadge";
import { getI18n } from "~/i18n";
import { LANGUAGES } from "~/i18n/languages";
import { pageTitle, requireLanguage } from "~/lib/loaders";
import { officialTextPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/official-text";

export function meta({ params }: Route.MetaArgs) {
  const lang = requireLanguage(params.lang);
  const { t } = getI18n(lang);
  return [
    { title: pageTitle(lang, t("lesson.fullLawTitle")) },
    { name: "description", content: t("officialText.metaDescription") },
    // UI text around the official French and Dutch text: it exists in every language.
    ...seoLinks(SITE_URL, { lang, availableLangs: LANGUAGES, pathFor: officialTextPath }),
  ];
}

/** /{lang}/official-text: the complete 1975 code as Justel publishes it, apart from the lessons. */
export default function OfficialTextPage({ params }: Route.ComponentProps) {
  const { t } = useTranslation();
  const lang = requireLanguage(params.lang);
  return (
    <article className="flex flex-col gap-6 surface px-5 py-7 sm:px-10 sm:py-10">
      <LawUpdateBadge lang={lang} />
      <header className="flex flex-col gap-3">
        <h1 className="font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
          {t("lesson.fullLawTitle")}
        </h1>
        <p className="max-w-3xl leading-7 text-ink-soft">{t("lesson.fullLawDescription")}</p>
      </header>
      <FullLawText appLanguage={lang} />
    </article>
  );
}
