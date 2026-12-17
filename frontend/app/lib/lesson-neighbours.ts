import type { ChapterSummary, LessonSummary } from "./api-types";

/** A lesson with its chapter and its number in the contents ("2.3"). */
export interface LessonPlace {
  chapter: ChapterSummary;
  lesson: LessonSummary;
  number: string;
}

export interface LessonNeighbours {
  previous?: LessonPlace;
  /** The next lesson in the chapter, else the first lesson of the next chapter. */
  next?: LessonPlace;
  /** At a chapter's last lesson, when the chapter has practice questions. */
  chapterQuiz?: ChapterSummary;
}

/** The lessons in reading order, numbered as the sidebar numbers them. */
function readingOrder(chapters: readonly ChapterSummary[]): LessonPlace[] {
  return chapters.flatMap((chapter) =>
    chapter.lessons.map((lesson, index) => ({
      chapter,
      lesson,
      number: `${String(chapter.position)}.${String(index + 1)}`,
    })),
  );
}

/** Where to go from a lesson: the lessons before and after it, and its chapter's quiz. */
export function lessonNeighbours(
  chapters: readonly ChapterSummary[],
  chapterSlug: string,
  lessonSlug: string,
): LessonNeighbours {
  const order = readingOrder(chapters);
  const index = order.findIndex(
    (place) => place.chapter.slug === chapterSlug && place.lesson.slug === lessonSlug,
  );
  if (index < 0) return {};
  const here = order[index];
  const previous = order[index - 1];
  const next = order[index + 1];
  const lastOfChapter = next?.chapter.slug !== chapterSlug;
  return {
    ...(previous && { previous }),
    ...(next && { next }),
    ...(here && lastOfChapter && here.chapter.questionCount > 0 && { chapterQuiz: here.chapter }),
  };
}
