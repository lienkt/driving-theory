import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import type { Language } from "~/i18n/languages";
import { signImageUrl, signPath, signsPath } from "~/lib/paths";

import {
  buildRound,
  inCategories,
  inLanguage,
  QUESTION_SECONDS,
  type QuizQuestion,
  type QuizSign,
  quizTimerOn,
  quizTimerServerSnapshot,
  ROUND_SIZES,
  roundLength,
  type RoundSize,
  setQuizTimer,
  subscribeQuizTimer,
  TIMED_OUT,
} from "./quiz";

export interface QuizCategory {
  slug: string;
  code: string;
  name: string;
  /** How many of its signs the quiz can ask about. */
  count: number;
}

interface Round {
  questions: QuizQuestion[];
  /** The slug picked for each question answered so far; TIMED_OUT when time ran out. */
  answers: string[];
  /** Whether this round has the countdown. */
  timed: boolean;
}

const LETTERS = ["A", "B", "C", "D"];
const LIMIT_MS = QUESTION_SECONDS * 1000;

/** The sign's picture, described neutrally so the alt text never gives the answer away. */
function QuizPicture({ sign, alt, size }: { sign: QuizSign; alt: string; size: number }) {
  return (
    <img
      src={signImageUrl(sign.imagePath)}
      alt={alt}
      width={size}
      height={size}
      className="flex-none object-contain"
      style={{ width: size, height: size }}
    />
  );
}

/**
 * The sign quiz (/{lang}/signs/quiz). The start screen (what the pre-rendered page shows)
 * picks the signs, how many questions and whether there is a countdown; rounds are drawn in
 * the browser, in a new random order each time. Each question is a picture and four names.
 * With the countdown, a question left unanswered for QUESTION_SECONDS counts as wrong and
 * shows the right answer.
 */
export function SignQuiz({
  lang,
  signs,
  categories,
}: {
  lang: Language;
  signs: QuizSign[];
  categories: QuizCategory[];
}) {
  const { t } = useTranslation();
  // The chosen categories; none means all of them.
  const [picked, setPicked] = useState<readonly string[]>([]);
  const [size, setSize] = useState<RoundSize>(ROUND_SIZES[0]);
  const timerOn = useSyncExternalStore(subscribeQuizTimer, quizTimerOn, quizTimerServerSnapshot);
  const [round, setRound] = useState<Round | null>(null);
  // Answered (or timed out) but not yet moved on: the last answer belongs to the question shown.
  const [revealed, setRevealed] = useState(false);
  // When the question shown was put up, and the clock as of the last countdown tick.
  const [askedAt, setAskedAt] = useState(0);
  const [now, setNow] = useState(0);
  const questionHeading = useRef<HTMLHeadingElement>(null);
  const nextButton = useRef<HTMLButtonElement>(null);

  const index = round?.answers.length ?? 0;
  const counting = Boolean(round?.timed && !revealed && round.questions[index]);

  // Keyboard and screen-reader users land on each new question, then on "Next".
  useEffect(() => {
    if (round && !revealed) questionHeading.current?.focus();
  }, [round, index, revealed]);
  useEffect(() => {
    if (revealed) nextButton.current?.focus();
  }, [revealed]);

  // The countdown: ticks a few times a second; at zero the question counts as wrong.
  useEffect(() => {
    if (!counting) return;
    const timer = window.setInterval(() => {
      const time = Date.now();
      setNow(time);
      if (time - askedAt >= LIMIT_MS) {
        window.clearInterval(timer);
        setRound((r) => r && { ...r, answers: [...r.answers, TIMED_OUT] });
        setRevealed(true);
      }
    }, 200);
    return () => {
      window.clearInterval(timer);
    };
  }, [counting, askedAt]);

  const ask = () => {
    const time = Date.now();
    setAskedAt(time);
    setNow(time);
    setRevealed(false);
  };

  const pool = inCategories(signs, picked);

  // Every category picked one by one is the same as "all": show it that way.
  const toggleCategory = (slug: string) => {
    setPicked((current) => {
      const next = current.includes(slug)
        ? current.filter((other) => other !== slug)
        : [...current, slug];
      return next.length === categories.length ? [] : next;
    });
  };

  const start = () => {
    setRound({
      questions: buildRound(signs, {
        categorySlugs: picked,
        length: roundLength(size, pool.length),
      }),
      answers: [],
      timed: timerOn,
    });
    ask();
  };

  if (!round) {
    return (
      <StartScreen
        categories={categories}
        total={signs.length}
        available={pool.length}
        picked={picked}
        size={size}
        timerOn={timerOn}
        onToggleCategory={toggleCategory}
        onAllCategories={() => {
          setPicked([]);
        }}
        onSize={setSize}
        onTimer={setQuizTimer}
        onStart={start}
      />
    );
  }

  // In the page's language, also when it changed during the round.
  const questions = inLanguage(round.questions, signs);
  const { answers } = round;
  const score = answers.filter((slug, i) => slug === questions[i]?.sign.slug).length;

  if (!revealed && !questions[index]) {
    return (
      <Results
        lang={lang}
        questions={questions}
        answers={answers}
        score={score}
        onPlayAgain={start}
        onChangeSigns={() => {
          setRound(null);
        }}
      />
    );
  }

  // While revealed, the question shown is the one just answered.
  const shownIndex = revealed ? index - 1 : index;
  const question = questions[shownIndex];
  if (!question) return null;
  const chosen = revealed ? answers[shownIndex] : undefined;
  const right = chosen === question.sign.slug;
  const timedOut = chosen === TIMED_OUT;
  const isLast = shownIndex === questions.length - 1;
  const msLeft = revealed ? 0 : Math.min(LIMIT_MS, Math.max(0, LIMIT_MS - (now - askedAt)));
  const secondsLeft = Math.ceil(msLeft / 1000);

  return (
    <section className="flex flex-col gap-5" aria-labelledby="quiz-question">
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between gap-3 text-sm font-semibold text-ink-soft">
          <span>
            {t("signs.quiz.progress", { index: shownIndex + 1, total: questions.length })}
          </span>
          <span className="rounded-full bg-chip px-3 py-1 font-display font-extrabold text-ink">
            {t("signs.quiz.score", { score })}
          </span>
        </div>
        <div
          className="h-2 overflow-hidden rounded-full bg-chip"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={questions.length}
          aria-valuenow={answers.length}
          aria-label={t("signs.quiz.progress", { index: shownIndex + 1, total: questions.length })}
        >
          <div
            className="h-full rounded-full bg-gradient-to-r from-[#f5862f] to-accent transition-[width] duration-300"
            style={{ width: `${String((answers.length / questions.length) * 100)}%` }}
          />
        </div>
      </div>

      <div className="surface flex flex-col items-center gap-4 rounded-2xl px-4 py-6 sm:px-8">
        {round.timed && <Countdown msLeft={msLeft} secondsLeft={secondsLeft} />}
        <QuizPicture sign={question.sign} alt={t("signs.quiz.pictureAlt")} size={160} />
        <h2
          id="quiz-question"
          ref={questionHeading}
          tabIndex={-1}
          className="font-display text-xl font-extrabold tracking-tight outline-none sm:text-2xl"
        >
          {t("signs.quiz.prompt")}
        </h2>
      </div>

      <ul className="grid gap-2.5 sm:grid-cols-2">
        {question.options.map((option, i) => {
          const isRight = option.slug === question.sign.slug;
          const isChosen = option.slug === chosen;
          let state = "border-line bg-white hover:border-sign-blue hover:bg-sign-blue-tint";
          if (revealed) {
            if (isRight) state = "border-go bg-go-tint";
            else if (isChosen) state = "border-sign-red bg-sign-red-tint";
            else state = "border-line bg-white opacity-60";
          }
          return (
            <li key={option.slug}>
              <button
                type="button"
                disabled={revealed}
                aria-pressed={revealed ? isChosen : undefined}
                onClick={() => {
                  setRound({ ...round, answers: [...answers, option.slug] });
                  setRevealed(true);
                }}
                className={`flex min-h-14 w-full items-center gap-3 rounded-xl border-2 px-3 py-2.5 text-left text-[0.9375rem] leading-snug font-semibold text-ink transition-colors disabled:cursor-default ${state}`}
              >
                <span
                  aria-hidden="true"
                  className={`flex size-8 flex-none items-center justify-center rounded-lg font-display text-sm font-black ${
                    revealed && isRight
                      ? "bg-go text-white"
                      : revealed && isChosen
                        ? "bg-sign-red text-white"
                        : "bg-chip text-ink-soft"
                  }`}
                >
                  {revealed && isRight ? "✓" : revealed && isChosen ? "✗" : LETTERS[i]}
                </span>
                <span>{option.name}</span>
              </button>
            </li>
          );
        })}
      </ul>

      <div aria-live="polite">
        {revealed && (
          <div
            className={`flex flex-col gap-3 rounded-2xl border-l-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between ${
              right ? "border-go bg-go-tint" : "border-sign-red bg-sign-red-tint"
            }`}
          >
            <div className="flex flex-col gap-1">
              {right ? (
                <p className="font-display text-lg font-extrabold text-go">
                  {t("signs.quiz.correct")}
                </p>
              ) : (
                <p className="text-ink">
                  <span className="font-semibold">
                    {timedOut ? `⏱ ${t("signs.quiz.timeUp")}` : t("signs.quiz.wrong")}
                  </span>{" "}
                  <span className="font-display font-extrabold">{question.sign.name}</span>
                </p>
              )}
              <Link
                to={signPath(lang, question.sign.categorySlug, question.sign.slug)}
                target="_blank"
                rel="noopener"
                className="w-fit text-sm font-medium text-sign-blue underline underline-offset-4"
              >
                {t("signs.quiz.seeSign")} ({question.sign.code})
              </Link>
            </div>
            <button ref={nextButton} type="button" onClick={ask} className="btn-accent gap-2 px-6">
              {isLast ? t("signs.quiz.finish") : t("signs.quiz.next")}
              <span aria-hidden="true">→</span>
            </button>
          </div>
        )}
      </div>
    </section>
  );
}

/** A shrinking bar and the seconds left: blue, then orange (≤ 5 s), then red (≤ 3 s). */
function Countdown({ msLeft, secondsLeft }: { msLeft: number; secondsLeft: number }) {
  const { t } = useTranslation();
  const tone =
    secondsLeft <= 3
      ? { bar: "bg-sign-red", text: "text-sign-red" }
      : secondsLeft <= 5
        ? { bar: "bg-accent", text: "text-accent-dark" }
        : { bar: "bg-sign-blue", text: "text-sign-blue" };
  return (
    <div
      role="timer"
      aria-label={t("signs.quiz.timeLeft", { seconds: secondsLeft })}
      className="flex w-full max-w-sm items-center gap-3"
    >
      <span
        aria-hidden="true"
        className={`w-12 flex-none font-display text-lg font-black tabular-nums ${tone.text}`}
      >
        ⏱ {secondsLeft}
      </span>
      <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-chip">
        <div
          className={`h-full rounded-full motion-safe:transition-[width] motion-safe:duration-200 motion-safe:ease-linear ${tone.bar}`}
          style={{ width: `${String((msLeft / LIMIT_MS) * 100)}%` }}
        />
      </div>
    </div>
  );
}

/** One group of pill-shaped radio buttons on the start screen. */
function ChoiceGroup<T>({
  legend,
  name,
  choices,
  selected,
  onSelect,
}: {
  legend: string;
  name: string;
  choices: { value: T; label: string; count?: number }[];
  selected: T;
  onSelect: (value: T) => void;
}) {
  return (
    <fieldset className="flex flex-col">
      <legend className="mb-3 font-display text-lg font-extrabold">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {choices.map((choice) => {
          const checked = choice.value === selected;
          return (
            <label
              key={String(choice.value)}
              className={`flex min-h-11 cursor-pointer items-center gap-2 rounded-full border-2 px-4 py-2 text-sm font-semibold transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-sign-blue ${
                checked
                  ? "border-sign-blue bg-sign-blue text-white"
                  : "border-line bg-white text-ink hover:border-sign-blue"
              }`}
            >
              <input
                type="radio"
                name={name}
                className="sr-only"
                checked={checked}
                onChange={() => {
                  onSelect(choice.value);
                }}
              />
              {choice.label}
              {choice.count !== undefined && (
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-bold ${checked ? "bg-white/20" : "bg-chip text-ink-soft"}`}
                >
                  {choice.count}
                </span>
              )}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** A pill-shaped checkbox: several can be on at once, and a ✓ says so. */
function TogglePill({
  label,
  count,
  checked,
  onChange,
}: {
  label: string;
  count: number;
  checked: boolean;
  onChange: () => void;
}) {
  return (
    <label
      className={`flex min-h-11 cursor-pointer items-center gap-2 rounded-full border-2 px-4 py-2 text-sm font-semibold transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-sign-blue ${
        checked
          ? "border-sign-blue bg-sign-blue text-white"
          : "border-line bg-white text-ink hover:border-sign-blue"
      }`}
    >
      <input type="checkbox" className="sr-only" checked={checked} onChange={onChange} />
      <span
        aria-hidden="true"
        className={`flex size-5 flex-none items-center justify-center rounded-full border-2 ${
          checked ? "border-white bg-white text-sign-blue" : "border-line-strong"
        }`}
      >
        {checked && (
          <svg viewBox="0 0 12 12" className="size-3" fill="none">
            <path
              d="M2.5 6.5l2.5 2.5 4.5-5"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        )}
      </span>
      {label}
      <span
        className={`rounded-full px-2 py-0.5 text-xs font-bold ${checked ? "bg-white/20" : "bg-chip text-ink-soft"}`}
      >
        {count}
      </span>
    </label>
  );
}

function StartScreen({
  categories,
  total,
  available,
  picked,
  size,
  timerOn,
  onToggleCategory,
  onAllCategories,
  onSize,
  onTimer,
  onStart,
}: {
  categories: QuizCategory[];
  total: number;
  /** Signs in the chosen categories (or all). */
  available: number;
  /** The chosen categories; none means all. */
  picked: readonly string[];
  size: RoundSize;
  timerOn: boolean;
  onToggleCategory: (slug: string) => void;
  onAllCategories: () => void;
  onSize: (size: RoundSize) => void;
  onTimer: (on: boolean) => void;
  onStart: () => void;
}) {
  const { t } = useTranslation();
  // Only lengths below what the chosen categories hold; "all" covers the rest.
  const sizes = ROUND_SIZES.filter((n) => n < available);
  const shownSize: RoundSize = size !== "all" && size < available ? size : "all";
  return (
    <section className="surface flex flex-col gap-6 rounded-2xl px-5 py-6 sm:px-8">
      <fieldset className="flex flex-col" aria-describedby="quiz-category-hint">
        <legend className="font-display text-lg font-extrabold">
          {t("signs.quiz.chooseCategory")}
        </legend>
        <p id="quiz-category-hint" className="mt-0.5 mb-3 text-sm text-muted">
          {t("signs.quiz.chooseCategoryHint")}
        </p>
        <div className="flex flex-wrap gap-2">
          <TogglePill
            label={t("signs.quiz.allCategories")}
            count={total}
            checked={picked.length === 0}
            onChange={onAllCategories}
          />
          {categories.map((category) => (
            <TogglePill
              key={category.slug}
              label={category.name}
              count={category.count}
              checked={picked.includes(category.slug)}
              onChange={() => {
                onToggleCategory(category.slug);
              }}
            />
          ))}
        </div>
      </fieldset>
      <ChoiceGroup<RoundSize>
        legend={t("signs.quiz.questionCount")}
        name="quiz-size"
        choices={[
          ...sizes.map((n) => ({ value: n, label: String(n) })),
          { value: "all" as const, label: t("signs.quiz.allQuestions", { count: available }) },
        ]}
        selected={shownSize}
        onSelect={onSize}
      />
      <label className="flex w-fit cursor-pointer items-center gap-3 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-4 has-[:focus-visible]:outline-sign-blue">
        <input
          type="checkbox"
          role="switch"
          className="peer sr-only"
          checked={timerOn}
          onChange={(event) => {
            onTimer(event.target.checked);
          }}
        />
        <span
          aria-hidden="true"
          className="relative h-7 w-12 flex-none rounded-full bg-line-strong transition-colors peer-checked:bg-go after:absolute after:top-1 after:left-1 after:size-5 after:rounded-full after:bg-white after:shadow after:transition-transform peer-checked:after:translate-x-5"
        />
        <span className="font-semibold text-ink">
          ⏱ {t("signs.quiz.timer", { seconds: QUESTION_SECONDS })}
        </span>
      </label>
      <button
        type="button"
        onClick={onStart}
        className="btn-accent w-full gap-2 px-6 text-lg sm:w-fit"
      >
        {t("signs.quiz.start")}
        <span aria-hidden="true">→</span>
      </button>
    </section>
  );
}

function Results({
  lang,
  questions,
  answers,
  score,
  onPlayAgain,
  onChangeSigns,
}: {
  lang: Language;
  questions: QuizQuestion[];
  answers: string[];
  score: number;
  onPlayAgain: () => void;
  onChangeSigns: () => void;
}) {
  const { t } = useTranslation();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, []);
  const total = questions.length;
  const message =
    score === total
      ? t("signs.quiz.perfect")
      : score >= Math.ceil(total * 0.7)
        ? t("signs.quiz.good")
        : t("signs.quiz.practice");
  const mistakes = questions.flatMap((question, i) =>
    answers[i] === question.sign.slug
      ? []
      : [{ sign: question.sign, timedOut: answers[i] === TIMED_OUT }],
  );

  return (
    <section className="flex flex-col gap-5" aria-labelledby="quiz-result">
      <div className="surface flex flex-col items-center gap-2 rounded-2xl px-5 py-7 text-center">
        <h2
          id="quiz-result"
          ref={heading}
          tabIndex={-1}
          className="text-sm font-semibold tracking-wide text-muted uppercase outline-none"
        >
          {t("signs.quiz.resultTitle")}
        </h2>
        <p className="font-display text-5xl font-black tracking-tight text-sign-blue">
          {t("signs.quiz.result", { score, total })}
        </p>
        <p className="text-ink-soft">{message}</p>
        <div className="mt-3 flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
          <button type="button" onClick={onPlayAgain} className="btn-accent gap-2 px-6">
            {t("signs.quiz.playAgain")}
          </button>
          <button
            type="button"
            onClick={onChangeSigns}
            className="min-h-11 rounded-[0.875rem] border-2 border-line bg-white px-5 font-display font-extrabold text-ink hover:border-sign-blue"
          >
            {t("signs.quiz.changeSigns")}
          </button>
        </div>
      </div>

      {mistakes.length > 0 && (
        <section className="flex flex-col gap-3" aria-labelledby="quiz-mistakes">
          <h3 id="quiz-mistakes" className="font-display text-lg font-extrabold">
            {t("signs.quiz.mistakes")}
          </h3>
          <ul className="grid gap-2 sm:grid-cols-2">
            {mistakes.map(({ sign, timedOut }) => (
              <li key={sign.slug}>
                <Link
                  to={signPath(lang, sign.categorySlug, sign.slug)}
                  className="tile flex h-full items-center gap-3 px-3 py-2.5 text-ink no-underline"
                >
                  <QuizPicture sign={sign} alt="" size={48} />
                  <span className="flex min-w-0 flex-col">
                    <span className="flex items-center gap-2 font-display text-xs font-black text-muted">
                      {sign.code}
                      {timedOut && (
                        <span className="rounded-full bg-sign-red-tint px-2 py-0.5 font-sans text-[0.6875rem] font-bold text-sign-red">
                          ⏱ {t("signs.quiz.timedOut")}
                        </span>
                      )}
                    </span>
                    <span className="text-sm leading-snug font-semibold">{sign.name}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <Link
        to={signsPath(lang)}
        className="w-fit text-sm font-medium text-sign-blue underline underline-offset-4"
      >
        ← {t("signs.quiz.backToSigns")}
      </Link>
    </section>
  );
}
