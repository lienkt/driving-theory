import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { numberedLessonTitle } from "~/lib/lesson-number";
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

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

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
    <div className="flex flex-col gap-6">
      <article className="flex flex-col gap-6 rounded-2xl border border-line bg-white px-5 py-7 sm:px-10 sm:py-10">
        <FallbackNotice lang={lang} contentLang={chapter.contentLang} />
        <header className="flex items-center gap-4 sm:gap-5">
          <span aria-hidden="true" className="sign-tile size-14 text-2xl sm:size-16 sm:text-3xl">
            {chapter.position}
          </span>
          <div className="min-w-0">
            <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
              {t("chapter.number", { number: chapter.position })}
            </p>
            <h1 className="font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
              {chapter.title}
            </h1>
          </div>
        </header>
        {chapter.description && (
          <p className="max-w-[40em] text-lg text-ink-soft">{chapter.description}</p>
        )}

        <section aria-labelledby="lessons" className="flex flex-col gap-3">
          <h2 id="lessons" className="font-display text-2xl font-extrabold tracking-tight">
            {t("chapter.lessons")}
          </h2>
          {chapter.lessons.length === 0 ? (
            <p className="rounded-xl border-[1.5px] border-dashed border-line-strong px-4 py-3.5 text-muted">
              {t("chapter.noLessons")}
            </p>
          ) : (
            <ol className="flex flex-col gap-2">
              {chapter.lessons.map((lesson, index) => {
                const numberedTitle = numberedLessonTitle(lesson.title);
                return (
                  <li key={lesson.slug}>
                    <Link
                      to={lessonPath(lang, chapter.slug, lesson.slug)}
                      className="flex min-h-11 items-center gap-3.5 rounded-xl border border-line px-4 py-3 font-medium text-ink no-underline transition-colors hover:border-sign-blue"
                    >
                      <span
                        aria-hidden="true"
                        className="flex min-h-7 min-w-7 flex-none items-center justify-center rounded-md bg-sign-blue-tint px-1.5 font-display text-xs font-extrabold text-sign-blue"
                      >
                        {numberedTitle?.reference ?? index + 1}
                      </span>
                      <span className="min-w-0 flex-1">{numberedTitle?.title ?? lesson.title}</span>
                    </Link>
                  </li>
                );
              })}
            </ol>
          )}
        </section>
      </article>

      {chapter.questionCount > 0 && (
        <section className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-2xl bg-sign-blue px-6 py-5 text-white shadow-[inset_0_0_0_4px_var(--color-sign-blue),inset_0_0_0_6px_#fff] sm:px-7">
          <p className="max-w-[32em] text-[0.9375rem] text-sign-blue-tint">
            {t("chapter.quizHint")}
          </p>
          <Link
            to={quizPath(lang, chapter.slug)}
            className="inline-flex min-h-11 items-center rounded-xl bg-white px-5 py-2 font-display font-extrabold text-sign-blue no-underline hover:bg-sign-blue-tint"
          >
            {t("chapter.quizLink", { count: chapter.questionCount })}
          </Link>
        </section>
      )}
    </div>
  );
}
