import { useCallback, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { LawLinkList } from "~/components/LawLinkList";
import { LawUpdateBadge } from "~/components/LawUpdateBadge";
import { LessonOutline } from "~/components/LessonOutline";
import { MarkdownBody, type RenderSign } from "~/components/MarkdownBody";
import { LessonPager } from "~/features/navigation/LessonPager";
import { useAnchorInAddress } from "~/features/navigation/useAnchorInAddress";
import { loadLessonSigns } from "~/features/signs/lesson-signs";
import { SignMentionButton, SignMentionDialog } from "~/features/signs/SignMentionDialog";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { numberedLessonTitle } from "~/lib/lesson-number";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { markdownAnchors, markdownHeadings } from "~/lib/markdown";
import { chapterPath, lessonPath, officialTextPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/lesson";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const api = createApiClient();
  const lesson = unwrap(
    await api.GET("/api/v1/chapters/{chapter}/lessons/{lesson}", {
      params: { path: { chapter: params.chapter, lesson: params.lesson }, query: { lang } },
    }),
    `GET /api/v1/chapters/${params.chapter}/lessons/${params.lesson}`,
  );
  // The signs its text mentions, for the popup a sign code opens.
  const signs = await loadLessonSigns(api, lang, lesson.bodyMd);
  return { lang, lesson, signs };
}

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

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
  const { lang, lesson, signs } = loaderData;
  const headings = markdownHeadings(lesson.bodyMd);
  // "#2.12" in the address follows the reader; the language switcher carries it along.
  const anchors = useMemo(() => markdownAnchors(lesson.bodyMd), [lesson.bodyMd]);
  useAnchorInAddress(anchors);
  // A sign code in the text opens the sign in a popup over the lesson.
  const [openSign, setOpenSign] = useState<string | null>(null);
  const renderSign = useCallback<RenderSign>(
    (mention, key) => (
      <SignMentionButton
        key={key}
        mention={mention}
        available={mention.code in signs}
        onOpen={setOpenSign}
      />
    ),
    [signs],
  );
  // Long lessons: opening and closing the popup must not redraw the whole text.
  const body = useMemo(
    () => <MarkdownBody markdown={lesson.bodyMd} renderSign={renderSign} />,
    [lesson.bodyMd, renderSign],
  );
  // "Titre II · Articles 9–11 — Place et vitesse": the articles above, the topic as heading.
  const numbered = numberedLessonTitle(lesson.title);

  return (
    <article className="flex flex-col gap-6 surface px-5 py-7 sm:px-10 sm:py-10">
      <FallbackNotice lang={lang} contentLang={lesson.contentLang} />
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <Link
          to={chapterPath(lang, lesson.chapter.slug)}
          className="w-fit font-medium text-sign-blue underline underline-offset-4"
        >
          {lesson.chapter.title}
        </Link>
        <LawUpdateBadge lang={lang} />
      </div>
      <header>
        <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
          {numbered ? lesson.title.split(" — ")[0] : t("chapter.lessons")}
        </p>
        <h1 className="mt-2 font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
          {numbered?.title ?? lesson.title}
        </h1>
      </header>
      <LessonOutline headings={headings} label={t("lesson.contents")} />
      {body}
      <SignMentionDialog
        lang={lang}
        code={openSign}
        sign={openSign ? signs[openSign] : undefined}
        onClose={() => {
          setOpenSign(null);
        }}
      />
      <LessonPager lang={lang} chapterSlug={lesson.chapter.slug} lessonSlug={lesson.slug} />
      {lesson.lawReferences.length > 0 && (
        <section aria-labelledby="law-references" className="border-t border-line pt-5">
          <h2 id="law-references" className="mb-3 font-display text-xl font-extrabold">
            {getI18n(lang).t("home.step2Title")}
          </h2>
          <LawLinkList links={lesson.lawReferences} />
          {lesson.lawReferences.some((reference) => reference.key.startsWith("code-1975:")) && (
            <Link
              to={officialTextPath(lang)}
              className="mt-4 inline-block font-medium text-sign-blue underline underline-offset-4"
            >
              {t("lesson.readFullText")} <span aria-hidden="true">→</span>
            </Link>
          )}
        </section>
      )}
    </article>
  );
}
