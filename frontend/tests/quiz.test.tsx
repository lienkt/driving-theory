import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import { getI18n } from "~/i18n";
import fr from "~/i18n/locales/fr.json";
import type { QuizQuestion, QuizResponse } from "~/lib/api-types";
import QuizPage from "~/routes/quiz";

// Placeholder test data shaped like the API response; not real driving-theory content.
const question = (key: string, correct: string): QuizQuestion => ({
  key,
  position: 1,
  prompt: `Prompt ${key}`,
  explanation: `Explanation ${key}`,
  isSeriousFault: false,
  regions: [],
  options: [
    { key: "a", text: `A ${key}` },
    { key: "b", text: `B ${key}` },
  ],
  correctOptionKey: correct,
  lesson: { slug: "limits", title: "Limits" },
  lawReference: {
    key: "code-test:art-10",
    act: "Code test",
    article: "Art. 10",
    heading: "Vitesse",
    verified: false,
    url: "https://example.invalid/fr",
    urlLang: "fr",
  },
});

const quiz: QuizResponse = {
  chapter: { slug: "speed", title: "La vitesse" },
  contentLang: "fr",
  availableLangs: ["en", "fr"],
  questions: [question("q1", "a"), question("q2", "b")],
};

function renderQuiz() {
  const Stub = createRoutesStub([
    {
      path: "/:lang/:chapter/quiz",
      Component: QuizPage as never,
      loader: () => ({ lang: "fr", quiz }),
    },
  ]);
  render(
    <I18nextProvider i18n={getI18n("fr")}>
      <Stub initialEntries={["/fr/speed/quiz"]} />
    </I18nextProvider>,
  );
}

describe("chapter quiz (Phase 6)", () => {
  it("shows one question at a time, the feedback, the law and the lesson, then the score", async () => {
    const user = userEvent.setup();
    renderQuiz();

    expect(
      await screen.findByRole("heading", { level: 1, name: "Questions : La vitesse" }),
    ).toBeVisible();
    expect(screen.getByText("Question 1 sur 2")).toBeInTheDocument();
    expect(screen.queryByText("Explanation q1")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /A q1/ }));
    expect(screen.getByText(fr.quiz.correct)).toBeInTheDocument();
    expect(screen.getByText("Explanation q1")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Art. 10 – Vitesse" })).toHaveAttribute(
      "href",
      "https://example.invalid/fr",
    );
    expect(screen.getByRole("link", { name: "Lire la leçon : Limits" })).toHaveAttribute(
      "href",
      "/fr/speed/limits",
    );
    expect(screen.getByRole("button", { name: /B q1/ })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: fr.quiz.next }));
    expect(screen.getByText("Question 2 sur 2")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /A q2/ }));
    expect(screen.getByText(fr.quiz.wrong)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: fr.quiz.finish }));
    expect(screen.getByText("Vous avez bien répondu à 1 questions sur 2.")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: fr.quiz.restart }));
    expect(screen.getByText("Question 1 sur 2")).toBeInTheDocument();
  });
});
