import { useState } from "react";
import { useTranslation } from "react-i18next";
import { data, Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { LawLinkList } from "~/components/LawLinkList";
import { getI18n } from "~/i18n";
import type { Language } from "~/i18n/languages";
import type { QuizQuestion } from "~/lib/api-types";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { chapterPath, lessonPath, quizPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

interface QuizRouteParams {
  lang?: string;
  chapter?: string;
}

export async function loader({ params }: { params: QuizRouteParams }) {
  const lang = requireLanguage(params.lang);
  const chapter = params.chapter;
  if (chapter === undefined) throw data(null, { status: 404 });
  const quiz = unwrap(
    await createApiClient().GET("/api/v1/chapters/{chapter}/quiz", {
      params: { path: { chapter }, query: { lang } },
    }),
    `GET /api/v1/chapters/${chapter}/quiz`,
  );
  return { lang, quiz };
}

type QuizLoaderData = Awaited<ReturnType<typeof loader>>;

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

export function meta({ loaderData }: { loaderData: QuizLoaderData }) {
  const { lang, quiz } = loaderData;
  const { t } = getI18n(lang);
  return [
    { title: pageTitle(lang, t("quiz.title", { chapter: quiz.chapter.title })) },
    { name: "description", content: t("quiz.metaDescription", { chapter: quiz.chapter.title }) },
    ...seoLinks(SITE_URL, {
      lang,
      availableLangs: quiz.availableLangs,
      pathFor: (l) => quizPath(l, quiz.chapter.slug),
    }),
  ];
}

/**
 * /{lang}/{chapter}/quiz: one question at a time (D3). The answer is checked in the
 * browser: the page already has the correct option and the explanation (ADR-003).
 */
export default function QuizPage({ loaderData }: { loaderData: QuizLoaderData }) {
  const { t } = useTranslation();
  const { lang, quiz } = loaderData;
  const [index, setIndex] = useState(0);
  const [chosen, setChosen] = useState<string | null>(null);
  const [correctCount, setCorrectCount] = useState(0);
  const [finished, setFinished] = useState(false);
  const total = quiz.questions.length;
  const question = quiz.questions[index];

  const answer = (key: string) => {
    if (chosen !== null || !question) return;
    setChosen(key);
    if (key === question.correctOptionKey) setCorrectCount((count) => count + 1);
  };
  const next = () => {
    if (index + 1 >= total) {
      setFinished(true);
      return;
    }
    setIndex(index + 1);
    setChosen(null);
  };
  const restart = () => {
    setIndex(0);
    setChosen(null);
    setCorrectCount(0);
    setFinished(false);
  };

  return (
    <article className="flex flex-col gap-6 rounded-2xl border border-line bg-white px-5 py-7 sm:px-10 sm:py-10">
      <FallbackNotice lang={lang} contentLang={quiz.contentLang} />
      <Link
        to={chapterPath(lang, quiz.chapter.slug)}
        className="w-fit font-medium text-sign-blue underline underline-offset-4"
      >
        {quiz.chapter.title}
      </Link>
      <header>
        <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
          {t("quiz.eyebrow")}
        </p>
        <h1 className="mt-2 font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
          {t("quiz.title", { chapter: quiz.chapter.title })}
        </h1>
      </header>

      {finished || !question ? (
        <section aria-labelledby="score" className="flex flex-col items-start gap-4">
          <h2 id="score" className="font-display text-2xl font-extrabold">
            {t("quiz.scoreTitle")}
          </h2>
          <p className="text-lg">{t("quiz.score", { correct: correctCount, total })}</p>
          <button type="button" onClick={restart} className={primaryButton}>
            {t("quiz.restart")}
          </button>
        </section>
      ) : (
        <QuestionCard
          key={question.key}
          lang={lang}
          chapterSlug={quiz.chapter.slug}
          question={question}
          number={index + 1}
          total={total}
          chosen={chosen}
          onAnswer={answer}
          onNext={next}
          last={index + 1 >= total}
        />
      )}
    </article>
  );
}

const primaryButton =
  "inline-flex min-h-11 items-center rounded-xl bg-sign-blue px-5 py-2 font-display font-extrabold text-white hover:bg-sign-blue-dark";

interface QuestionCardProps {
  lang: Language;
  chapterSlug: string;
  question: QuizQuestion;
  number: number;
  total: number;
  chosen: string | null;
  onAnswer: (key: string) => void;
  onNext: () => void;
  last: boolean;
}

function QuestionCard({
  lang,
  chapterSlug,
  question,
  number,
  total,
  chosen,
  onAnswer,
  onNext,
  last,
}: QuestionCardProps) {
  const { t } = useTranslation();
  const answered = chosen !== null;
  const right = chosen === question.correctOptionKey;

  return (
    <section aria-labelledby="question" className="flex flex-col gap-5">
      <div className="flex flex-col gap-2">
        <p className="text-sm font-semibold text-muted">
          {t("quiz.progress", { current: number, total })}
        </p>
        <div aria-hidden="true" className="h-1.5 overflow-hidden rounded-full bg-chip">
          <div
            className="h-full rounded-full bg-sign-blue"
            style={{ width: `${String((100 * (number - 1)) / total)}%` }}
          />
        </div>
      </div>
      <h2 id="question" className="font-display text-xl leading-snug font-extrabold sm:text-2xl">
        {question.prompt}
      </h2>
      {question.isSeriousFault && (
        <p className="w-fit rounded-full bg-sign-red-tint px-3 py-1 text-sm font-semibold text-sign-red">
          {t("quiz.seriousFault")}
        </p>
      )}
      <ul className="flex flex-col gap-2.5">
        {question.options.map((option, i) => {
          const isCorrect = option.key === question.correctOptionKey;
          const isChosen = option.key === chosen;
          let state = "border-line hover:border-sign-blue";
          if (answered && isCorrect) state = "border-go bg-go-tint";
          else if (answered && isChosen) state = "border-sign-red bg-sign-red-tint";
          else if (answered) state = "border-line opacity-70";
          return (
            <li key={option.key}>
              <button
                type="button"
                onClick={() => {
                  onAnswer(option.key);
                }}
                disabled={answered}
                aria-pressed={isChosen}
                className={`flex min-h-12 w-full items-center gap-3.5 rounded-xl border-2 px-4 py-3 text-left text-ink transition-colors disabled:cursor-default ${state}`}
              >
                <span
                  aria-hidden="true"
                  className="flex size-7 flex-none items-center justify-center rounded-md bg-chip font-display text-sm font-extrabold"
                >
                  {String.fromCharCode(65 + i)}
                </span>
                <span className="min-w-0 flex-1">{option.text}</span>
              </button>
            </li>
          );
        })}
      </ul>

      <div aria-live="polite">
        {answered && (
          <div
            className={`flex flex-col gap-3 rounded-xl px-5 py-4 ${right ? "bg-go-tint" : "bg-sign-red-tint"}`}
          >
            <p
              className={`font-display text-lg font-extrabold ${right ? "text-go" : "text-sign-red"}`}
            >
              {right ? t("quiz.correct") : t("quiz.wrong")}
            </p>
            <p className="text-ink-soft">{question.explanation}</p>
            <div className="flex flex-col gap-1.5">
              <p className="text-sm font-bold tracking-[0.08em] text-muted uppercase">
                {t("quiz.lawText")}
              </p>
              <LawLinkList links={[question.lawReference]} />
            </div>
            <Link
              to={lessonPath(lang, chapterSlug, question.lesson.slug)}
              className="w-fit font-medium text-sign-blue underline underline-offset-4"
            >
              {t("quiz.lesson", { title: question.lesson.title })}
            </Link>
          </div>
        )}
      </div>

      {answered && (
        <button type="button" onClick={onNext} className={`${primaryButton} self-start`}>
          {last ? t("quiz.finish") : t("quiz.next")}
        </button>
      )}
    </section>
  );
}
