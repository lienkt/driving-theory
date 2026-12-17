import { useTranslation } from "react-i18next";
import { Link, useRouteLoaderData } from "react-router";

import type { Language } from "~/i18n/languages";
import { lessonNeighbours, type LessonPlace } from "~/lib/lesson-neighbours";
import { numberedLessonTitle } from "~/lib/lesson-number";
import { lessonPath, quizPath, signQuizPath } from "~/lib/paths";
import { LAYOUT_ROUTE_ID, type loader as layoutLoader } from "~/routes/lang-layout";

/** "Titre II · Articles 9–11 — Place et vitesse" -> "Place et vitesse". */
const topic = (place: LessonPlace) =>
  numberedLessonTitle(place.lesson.title)?.title ?? place.lesson.title;

/**
 * The way on at the end of a lesson: a large card to the next lesson (after a chapter's
 * last lesson, the next chapter's first), the chapter's questions when it ends there, and
 * a small link back. After the very last lesson, the card leads to the sign quiz.
 */
export function LessonPager({
  lang,
  chapterSlug,
  lessonSlug,
}: {
  lang: Language;
  chapterSlug: string;
  lessonSlug: string;
}) {
  const { t } = useTranslation();
  const layout = useRouteLoaderData<typeof layoutLoader>(LAYOUT_ROUTE_ID);
  if (!layout) return null;
  const { previous, next, chapterQuiz } = lessonNeighbours(
    layout.chapters,
    chapterSlug,
    lessonSlug,
  );

  return (
    <nav aria-label={t("lesson.pager")} className="flex flex-col gap-3 border-t border-line pt-6">
      {next ? (
        <NextCard
          to={lessonPath(lang, next.chapter.slug, next.lesson.slug)}
          label={t("lesson.next")}
          title={`${next.number} · ${topic(next)}`}
        />
      ) : (
        <NextCard
          to={signQuizPath(lang)}
          label={t("lesson.allRead")}
          title={t("lesson.practiseSigns")}
        />
      )}
      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
        {previous && (
          <Link
            to={lessonPath(lang, previous.chapter.slug, previous.lesson.slug)}
            className="w-fit text-sm font-medium text-sign-blue underline underline-offset-4"
          >
            <span aria-hidden="true">← </span>
            {t("lesson.previous")}: {previous.number} · {topic(previous)}
          </Link>
        )}
        {chapterQuiz && (
          <Link
            to={quizPath(lang, chapterQuiz.slug)}
            className="w-fit text-sm font-semibold text-accent-dark underline underline-offset-4"
          >
            {t("lesson.chapterQuiz")}
          </Link>
        )}
      </div>
    </nav>
  );
}

function NextCard({ to, label, title }: { to: string; label: string; title: string }) {
  return (
    <Link
      to={to}
      className="btn-accent group w-full justify-between gap-4 px-5 py-4 text-left sm:px-6"
    >
      <span className="flex min-w-0 flex-col gap-0.5">
        <span className="text-xs font-bold tracking-[0.14em] text-white/85 uppercase">{label}</span>
        <span className="text-lg leading-snug sm:text-xl">{title}</span>
      </span>
      <span aria-hidden="true" className="text-2xl transition-transform group-hover:translate-x-1">
        →
      </span>
    </Link>
  );
}
