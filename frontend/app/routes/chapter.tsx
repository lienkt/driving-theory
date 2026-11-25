import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, unwrap } from "~/lib/loaders";
import { chapterPath, lessonPath, quizPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/chapter";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const chapter = unwrap(
    await createApiClient().GET("/api/v1/chapters/{chapter}", {
      params: { path: { chapter: params.chapter }, query: { lang } },
    }),
    `GET /api/v1/chapters/${params.chapter}`,
  );
  return { lang, chapter };
}

export function meta({ loaderData }: Route.MetaArgs) {
  const { lang, chapter } = loaderData;
  return [
    { title: pageTitle(lang, chapter.title) },
    {
      name: "description",
      content: chapter.description ?? getI18n(lang).t("home.metaDescription"),
    },
    ...seoLinks(SITE_URL, {
      lang,
      availableLangs: chapter.availableLangs,
      pathFor: (l) => chapterPath(l, chapter.slug),
    }),
  ];
}

/** /{lang}/{chapter}: chapter overview (D3). */
export default function ChapterPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, chapter } = loaderData;

  return (
    <>
      <FallbackNotice lang={lang} contentLang={chapter.contentLang} />
      <h1 className="text-3xl font-semibold">{chapter.title}</h1>
      {chapter.description && (
        <p className="mt-3 max-w-prose text-gray-700">{chapter.description}</p>
      )}

      <h2 className="mt-8 text-xl font-semibold">{t("chapter.lessons")}</h2>
      {chapter.lessons.length === 0 ? (
        <p className="mt-2 text-gray-600">{t("chapter.noLessons")}</p>
      ) : (
        <ol className="mt-3 list-decimal space-y-1 pl-6">
          {chapter.lessons.map((lesson) => (
            <li key={lesson.slug}>
              <Link
                to={lessonPath(lang, chapter.slug, lesson.slug)}
                className="text-teal-800 underline"
              >
                {lesson.title}
              </Link>
            </li>
          ))}
        </ol>
      )}

      {chapter.questionCount > 0 && (
        <p className="mt-8">
          <Link
            to={quizPath(lang, chapter.slug)}
            className="inline-block rounded bg-teal-700 px-4 py-2 font-medium text-white hover:bg-teal-800"
          >
            {t("chapter.quizLink", { count: chapter.questionCount })}
          </Link>
        </p>
      )}
    </>
  );
}
