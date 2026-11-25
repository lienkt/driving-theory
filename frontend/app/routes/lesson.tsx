import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, unwrap } from "~/lib/loaders";
import { chapterPath, lessonPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/lesson";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const lesson = unwrap(
    await createApiClient().GET("/api/v1/chapters/{chapter}/lessons/{lesson}", {
      params: { path: { chapter: params.chapter, lesson: params.lesson }, query: { lang } },
    }),
    `GET /api/v1/chapters/${params.chapter}/lessons/${params.lesson}`,
  );
  return { lang, lesson };
}

export function meta({ loaderData }: Route.MetaArgs) {
  const { lang, lesson } = loaderData;
  return [
    { title: pageTitle(lang, lesson.title) },
    { name: "description", content: lesson.metaDescription },
    ...seoLinks(SITE_URL, {
      lang,
      availableLangs: lesson.availableLangs,
      pathFor: (targetLang) => lessonPath(targetLang, lesson.chapter.slug, lesson.slug),
    }),
  ];
}

export default function LessonPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, lesson } = loaderData;

  return (
    <article className="flex flex-col gap-6 rounded-2xl border border-line bg-white px-5 py-7 sm:px-10 sm:py-10">
      <FallbackNotice lang={lang} contentLang={lesson.contentLang} />
      <Link
        to={chapterPath(lang, lesson.chapter.slug)}
        className="w-fit font-medium text-sign-blue underline underline-offset-4"
      >
        {lesson.chapter.title}
      </Link>
      <header>
        <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
          {t("chapter.lessons")}
        </p>
        <h1 className="mt-2 font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
          {lesson.title}
        </h1>
      </header>
      <div className="flex flex-col gap-4 text-base leading-7 text-ink-soft">
        {lesson.bodyMd.split(/\n\s*\n/).map((block, index) => {
          const heading = /^##\s+(.+)$/.exec(block);
          if (heading) {
            return (
              <h2
                key={index}
                className="font-display text-2xl leading-tight font-extrabold text-ink"
              >
                {heading[1]}
              </h2>
            );
          }
          return <p key={index}>{renderInlineMarkdown(block.replaceAll("\n", " "))}</p>;
        })}
      </div>
      {lesson.lawReferences.length > 0 && (
        <section aria-labelledby="law-references" className="border-t border-line pt-5">
          <h2 id="law-references" className="mb-3 font-display text-xl font-extrabold">
            {getI18n(lang).t("home.step2Title")}
          </h2>
          <ul className="flex flex-col gap-2">
            {lesson.lawReferences.map((reference) => (
              <li key={reference.key} className="flex flex-col">
                <a
                  href={reference.url}
                  target="_blank"
                  rel="noreferrer"
                  hrefLang={reference.urlLang}
                  className="font-medium text-sign-blue underline underline-offset-4"
                >
                  {reference.heading
                    ? `${reference.article} – ${reference.heading}`
                    : reference.article}
                </a>
                <span className="text-sm text-muted">{reference.act}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}

function renderInlineMarkdown(text: string) {
  return text
    .split(/(\*\*[^*]+\*\*)/g)
    .map((part, index) =>
      part.startsWith("**") && part.endsWith("**") ? (
        <strong key={index}>{part.slice(2, -2)}</strong>
      ) : (
        part
      ),
    );
}
