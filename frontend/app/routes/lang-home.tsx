import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { getI18n } from "~/i18n";
import { LANGUAGES } from "~/i18n/languages";
import { requireLanguage } from "~/lib/loaders";
import { chapterPath, homePath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/lang-home";
import { useLayoutData } from "./lang-layout";

export function meta({ params }: Route.MetaArgs) {
  const lang = requireLanguage(params.lang);
  const { t } = getI18n(lang);
  return [
    { title: t("home.metaTitle") },
    { name: "description", content: t("home.metaDescription") },
    // The home page is UI text only, so it exists in every language.
    ...seoLinks(SITE_URL, { lang, availableLangs: LANGUAGES, pathFor: homePath }),
  ];
}

/** /{lang}: the chapter list (D3). The data comes from the layout's loader. */
export default function LangHome() {
  const { t } = useTranslation();
  const { lang, chapters } = useLayoutData();

  return (
    <>
      <h1 className="text-3xl font-semibold">{t("app.name")}</h1>
      <p className="mt-3 max-w-prose text-gray-700">{t("home.intro")}</p>
      <ol className="mt-6 grid gap-3 sm:grid-cols-2">
        {chapters.map((chapter) => (
          <li key={chapter.slug}>
            <Link
              to={chapterPath(lang, chapter.slug)}
              className="block rounded-lg border border-gray-200 p-4 hover:border-teal-600"
            >
              <span className="block font-medium">{chapter.title}</span>
              <span className="mt-1 block text-sm text-gray-600">
                {t("home.chapterLessons", { count: chapter.lessons.length })}
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </>
  );
}
