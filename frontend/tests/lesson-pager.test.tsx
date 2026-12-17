import { render, screen } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet } from "react-router";
import { describe, expect, it } from "vitest";

import { LessonPager } from "~/features/navigation/LessonPager";
import { getI18n } from "~/i18n";
import type { ChapterSummary } from "~/lib/api-types";
import { lessonNeighbours } from "~/lib/lesson-neighbours";
import { LAYOUT_ROUTE_ID } from "~/routes/lang-layout";

// Placeholder chapters shaped like the API's; not real driving-theory content.
const lesson = (slug: string, position: number, title: string) => ({
  slug,
  position,
  title,
  regions: [],
  contentLang: "en" as const,
  availableLangs: ["en" as const],
});
const chapters: ChapterSummary[] = [
  {
    slug: "ch1",
    position: 1,
    title: "First chapter",
    contentLang: "en",
    questionCount: 2,
    lessons: [lesson("a", 1, "Lesson A"), lesson("b", 2, "Title I · Art. 2 — Lesson B")],
  },
  {
    slug: "ch2",
    position: 2,
    title: "Second chapter",
    contentLang: "en",
    questionCount: 0,
    lessons: [lesson("c", 1, "Title II · Articles 9–11 — Place and speed")],
  },
];

describe("the lessons around a lesson", () => {
  it("goes on within the chapter", () => {
    const { previous, next, chapterQuiz } = lessonNeighbours(chapters, "ch1", "a");
    expect(previous).toBeUndefined();
    expect(next?.lesson.slug).toBe("b");
    expect(next?.number).toBe("1.2");
    expect(chapterQuiz).toBeUndefined();
  });

  it("goes on to the next chapter, offering the chapter's questions", () => {
    const { previous, next, chapterQuiz } = lessonNeighbours(chapters, "ch1", "b");
    expect(previous?.lesson.slug).toBe("a");
    expect(next?.chapter.slug).toBe("ch2");
    expect(next?.number).toBe("2.1");
    expect(chapterQuiz?.slug).toBe("ch1");
  });

  it("has no next lesson after the last, and no quiz for a chapter without questions", () => {
    const { previous, next, chapterQuiz } = lessonNeighbours(chapters, "ch2", "c");
    expect(previous?.lesson.slug).toBe("b");
    expect(next).toBeUndefined();
    expect(chapterQuiz).toBeUndefined();
  });

  it("knows nothing about a lesson it cannot find", () => {
    expect(lessonNeighbours(chapters, "ch1", "missing")).toEqual({});
  });
});

function renderPager(chapterSlug: string, lessonSlug: string) {
  const Stub = createRoutesStub([
    {
      id: LAYOUT_ROUTE_ID,
      path: "/:lang",
      Component: Outlet,
      loader: () => ({ lang: "en", chapters }),
      children: [
        {
          path: ":chapter/:lesson",
          Component: () => (
            <LessonPager lang="en" chapterSlug={chapterSlug} lessonSlug={lessonSlug} />
          ),
        },
      ],
    },
  ]);
  render(
    <I18nextProvider i18n={getI18n("en")}>
      <Stub initialEntries={[`/en/${chapterSlug}/${lessonSlug}`]} />
    </I18nextProvider>,
  );
}

describe("the end of a lesson", () => {
  it("shows the next lesson, the previous one and the chapter's questions", async () => {
    renderPager("ch1", "b");

    const next = await screen.findByRole("link", { name: /Next lesson/ });
    expect(next).toHaveTextContent("2.1 · Place and speed");
    expect(next).toHaveAttribute("href", "/en/ch2/c");
    expect(screen.getByRole("link", { name: /Previous: 1\.1 · Lesson A/ })).toHaveAttribute(
      "href",
      "/en/ch1/a",
    );
    expect(
      screen.getByRole("link", { name: "Test yourself: questions on this chapter" }),
    ).toHaveAttribute("href", "/en/ch1/quiz");
  });

  it("leads to the sign quiz after the last lesson", async () => {
    renderPager("ch2", "c");

    const next = await screen.findByRole("link", { name: /You've read every lesson/ });
    expect(next).toHaveTextContent("Practise the road signs");
    expect(next).toHaveAttribute("href", "/en/signs/quiz");
    expect(screen.queryByRole("link", { name: /questions on this chapter/ })).toBeNull();
  });
});
