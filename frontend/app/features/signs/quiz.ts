/**
 * The sign quiz: a sign's picture, four names, one of them right. Rounds are drawn at random
 * in the browser from the signs that have both a picture and a name.
 */

/** Round lengths offered on the start screen, besides "all"; the first is the default. */
export const ROUND_SIZES = [10, 20, 30] as const;
export type RoundSize = (typeof ROUND_SIZES)[number] | "all";
export const ROUND_LENGTH = ROUND_SIZES[0];
export const OPTION_COUNT = 4;

/** Seconds to answer each question when the countdown is on. */
export const QUESTION_SECONDS = 15;
/** The answer recorded when time runs out: matches no sign. */
export const TIMED_OUT = "";

/** How many questions a round of `size` asks from a pool of `available` signs. */
export const roundLength = (size: RoundSize, available: number) =>
  size === "all" ? available : Math.min(size, available);

export interface QuizSign {
  code: string;
  slug: string;
  categorySlug: string;
  name: string;
  imagePath: string;
}

export interface QuizQuestion {
  sign: QuizSign;
  /** OPTION_COUNT signs in random order, `sign` among them; every name differs. */
  options: QuizSign[];
}

/** A random number in [0, 1), like Math.random; tests pass their own. */
export type Random = () => number;

/** Signs the quiz can ask about: those with a picture and a name. */
export function quizSigns(
  signs: readonly {
    code: string;
    slug: string;
    categorySlug: string;
    name?: string | null;
    imagePath?: string | null;
  }[],
): QuizSign[] {
  return signs.flatMap(({ code, slug, categorySlug, name, imagePath }) =>
    name && imagePath ? [{ code, slug, categorySlug, name, imagePath }] : [],
  );
}

/** A shuffled copy (Fisher–Yates). */
export function shuffle<T>(items: readonly T[], random: Random = Math.random): T[] {
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1));
    [copy[i], copy[j]] = [copy[j] as T, copy[i] as T];
  }
  return copy;
}

const sameName = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase();

/**
 * Wrong answers for `sign`: from its own category first, so the choice takes a close look,
 * then from the others. Never a name equal to the right one or to each other.
 */
function wrongAnswers(sign: QuizSign, all: readonly QuizSign[], random: Random): QuizSign[] {
  const others = all.filter((other) => other.slug !== sign.slug);
  const candidates = [
    ...shuffle(
      others.filter((other) => other.categorySlug === sign.categorySlug),
      random,
    ),
    ...shuffle(
      others.filter((other) => other.categorySlug !== sign.categorySlug),
      random,
    ),
  ];
  const picked: QuizSign[] = [];
  for (const candidate of candidates) {
    if (picked.length === OPTION_COUNT - 1) break;
    const names = [sign.name, ...picked.map((p) => p.name)];
    if (names.some((name) => sameName(name, candidate.name))) continue;
    picked.push(candidate);
  }
  return picked;
}

/** The signs of the chosen categories; none chosen means every category. */
export function inCategories<T extends { categorySlug: string }>(
  all: readonly T[],
  categorySlugs: readonly string[],
): readonly T[] {
  return categorySlugs.length > 0
    ? all.filter((sign) => categorySlugs.includes(sign.categorySlug))
    : all;
}

/**
 * A round of up to `length` questions about different signs, from the chosen categories
 * (none chosen: all), mixed in random order. Wrong answers may come from any category.
 */
export function buildRound(
  all: readonly QuizSign[],
  {
    categorySlugs = [],
    length = ROUND_LENGTH,
    random = Math.random,
  }: { categorySlugs?: readonly string[]; length?: number; random?: Random } = {},
): QuizQuestion[] {
  return shuffle(inCategories(all, categorySlugs), random)
    .slice(0, length)
    .map((sign) => ({
      sign,
      options: shuffle([sign, ...wrongAnswers(sign, all, random)], random),
    }));
}

/**
 * The round's questions with the signs as `signs` has them: switching language mid-round
 * reloads the signs, and the questions, answers and review list follow. Answers are slugs,
 * so the score stays. A sign the new language has no name for keeps its old one.
 */
export function inLanguage(
  questions: readonly QuizQuestion[],
  signs: readonly QuizSign[],
): QuizQuestion[] {
  const bySlug = new Map(signs.map((sign) => [sign.slug, sign]));
  const current = (sign: QuizSign) => bySlug.get(sign.slug) ?? sign;
  return questions.map(({ sign, options }) => ({
    sign: current(sign),
    options: options.map(current),
  }));
}

/*
 * Whether the countdown is on: on by default, and the switch on the start screen is
 * remembered in localStorage. A tiny external store for React's useSyncExternalStore; the
 * server snapshot is "on", like the default.
 */
const TIMER_KEY = "vroomie.signQuiz.timer";
const timerListeners = new Set<() => void>();

export function subscribeQuizTimer(listener: () => void): () => void {
  timerListeners.add(listener);
  return () => timerListeners.delete(listener);
}

export function quizTimerOn(): boolean {
  try {
    return window.localStorage.getItem(TIMER_KEY) !== "off";
  } catch {
    return true;
  }
}
export const quizTimerServerSnapshot = () => true;

export function setQuizTimer(on: boolean): void {
  try {
    window.localStorage.setItem(TIMER_KEY, on ? "on" : "off");
  } catch {
    // Storage unavailable: the switch still works until the page is left.
  }
  for (const listener of timerListeners) listener();
}
