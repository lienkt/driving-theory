import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Link, Outlet } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { QuizSign } from "~/features/signs/quiz";
import { getI18n } from "~/i18n";
import fr from "~/i18n/locales/fr.json";
import SignQuizPage from "~/routes/sign-quiz";

// Placeholder signs shaped like the API's SignRef; not real sign content.
const sign = (code: string, categorySlug: string, name: string): QuizSign => ({
  code,
  slug: code.toLowerCase(),
  categorySlug,
  name,
  imagePath: `code-test/${code}.svg`,
});
const dangers = Array.from({ length: 25 }, (_, i) => `A${String(i + 1)}`);
const signs = [
  ...dangers.map((code) => sign(code, "a", `Danger ${code} (test)`)),
  ...["C1", "C2"].map((code) => sign(code, "c", `Interdiction ${code} (test)`)),
];
// A third category, for choosing several.
const parking = ["E1", "E2"].map((code) => sign(code, "e", `Stationnement ${code} (test)`));
const data = {
  lang: "fr",
  signs,
  categories: [
    { slug: "a", code: "A", name: "Signaux de danger (test)", count: 25 },
    { slug: "c", code: "C", name: "Signaux d'interdiction (test)", count: 2 },
  ],
  contentLang: "fr",
  availableLangs: ["en", "fr", "nl", "vi"],
};

function renderQuiz(loaderData: typeof data = data) {
  const Stub = createRoutesStub([
    { path: "/:lang/signs/quiz", Component: SignQuizPage as never, loader: () => loaderData },
  ]);
  render(
    <I18nextProvider i18n={getI18n("fr")}>
      <Stub initialEntries={["/fr/signs/quiz"]} />
    </I18nextProvider>,
  );
}

/** The sign the current question shows, read from its picture. */
function askedSign(): QuizSign {
  const src = screen.getByRole("img", { name: fr.signs.quiz.pictureAlt }).getAttribute("src");
  const found = [...signs, ...parking].find((s) => src?.endsWith(`/${s.imagePath}`));
  if (!found) throw new Error(`no sign for picture ${String(src)}`);
  return found;
}

/** The answer buttons of the current question. */
const options = () =>
  screen.getAllByRole("listitem").map((item) => within(item).getByRole("button"));
const answerRight = () => {
  const name = askedSign().name;
  const button = options().find((b) => b.textContent.endsWith(name));
  if (!button) throw new Error(`right answer ${name} not shown`);
  fireEvent.click(button);
};
const answerWrong = () => {
  const name = askedSign().name;
  const button = options().find((b) => !b.textContent.endsWith(name));
  if (!button) throw new Error("no wrong answer shown");
  fireEvent.click(button);
};
const radio = (name: RegExp) => screen.getByRole("radio", { name });
const startButton = () => screen.getByRole("button", { name: fr.signs.quiz.start });
const timerSwitch = () => screen.getByRole("switch", { name: /Compte à rebours/ });

beforeEach(() => {
  localStorage.clear();
});
afterEach(() => {
  vi.useRealTimers();
});

describe("sign quiz page", () => {
  it("starts with all signs, 10 questions and the countdown on", async () => {
    renderQuiz();

    expect(await screen.findByRole("heading", { name: fr.signs.quiz.title })).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: /Tous les signaux/ })).toBeChecked();
    expect(radio(/^10$/)).toBeChecked();
    expect(radio(/^20$/)).not.toBeChecked();
    expect(radio(/Toutes \(27\)/)).not.toBeChecked();
    expect(screen.queryByRole("radio", { name: /^30$/ })).not.toBeInTheDocument(); // only 27 signs
    expect(timerSwitch()).toBeChecked();
  });

  it("offers only the lengths a category can fill", async () => {
    renderQuiz();
    fireEvent.click(
      await screen.findByRole("checkbox", { name: /Signaux d'interdiction \(test\)/ }),
    );

    expect(screen.queryByRole("radio", { name: /^10$/ })).not.toBeInTheDocument();
    expect(radio(/Toutes \(2\)/)).toBeChecked();
  });

  it("lets several categories be chosen, and asks only about their signs", async () => {
    renderQuiz({
      ...data,
      signs: [...signs, ...parking],
      categories: [
        ...data.categories,
        { slug: "e", code: "E", name: "Signaux de stationnement (test)", count: 2 },
      ],
    });
    const checkbox = (name: RegExp) => screen.getByRole("checkbox", { name });
    const all = await screen.findByRole("checkbox", { name: /Tous les signaux/ });

    fireEvent.click(checkbox(/Signaux d'interdiction/));
    fireEvent.click(checkbox(/Signaux de stationnement/));
    expect(checkbox(/Signaux d'interdiction/)).toBeChecked();
    expect(checkbox(/Signaux de stationnement/)).toBeChecked();
    expect(all).not.toBeChecked();
    expect(radio(/Toutes \(4\)/)).toBeChecked(); // 2 + 2 signs: fewer than 10

    // "All" clears the choice; choosing every category is "all" too.
    fireEvent.click(all);
    expect(all).toBeChecked();
    expect(checkbox(/Signaux d'interdiction/)).not.toBeChecked();
    for (const name of [
      /Signaux de danger/,
      /Signaux d'interdiction/,
      /Signaux de stationnement/,
    ]) {
      fireEvent.click(checkbox(name));
    }
    expect(all).toBeChecked();

    fireEvent.click(checkbox(/Signaux d'interdiction/));
    fireEvent.click(checkbox(/Signaux de stationnement/));
    fireEvent.click(startButton());
    const asked = new Set<string>();
    for (let i = 1; i <= 4; i += 1) {
      asked.add(askedSign().code);
      answerRight();
      fireEvent.click(
        screen.getByRole("button", { name: i === 4 ? fr.signs.quiz.finish : fr.signs.quiz.next }),
      );
    }
    expect([...asked].sort()).toEqual(["C1", "C2", "E1", "E2"]);
  });

  it("follows a language switch in the middle of a round", async () => {
    // The same signs, named in "English" on /en/.
    const inLang = (lang: string) => ({
      ...data,
      lang,
      signs: signs.map((s) => ({ ...s, name: lang === "en" ? `${s.name} EN` : s.name })),
    });
    const Stub = createRoutesStub([
      {
        path: "/:lang",
        Component: () => (
          <>
            <Link to="/en/signs/quiz">EN</Link>
            <Outlet />
          </>
        ),
        children: [
          {
            path: "signs/quiz",
            Component: SignQuizPage as never,
            loader: ({ params }) => inLang(params.lang ?? "fr"),
          },
        ],
      },
    ]);
    render(
      <I18nextProvider i18n={getI18n("fr")}>
        <Stub initialEntries={["/fr/signs/quiz"]} />
      </I18nextProvider>,
    );
    fireEvent.click(await screen.findByRole("button", { name: fr.signs.quiz.start }));
    answerRight();
    fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.next }));
    expect(screen.getByText("Question 2 sur 10")).toBeInTheDocument();
    expect(screen.getByText("Score : 1")).toBeInTheDocument();
    expect(options().every((b) => !b.textContent.endsWith(" EN"))).toBe(true);

    fireEvent.click(screen.getByRole("link", { name: "EN" }));

    // Same question, same score; the answers now in the new language.
    await screen.findAllByText(/ EN$/);
    expect(screen.getByText("Question 2 sur 10")).toBeInTheDocument();
    expect(screen.getByText("Score : 1")).toBeInTheDocument();
    expect(options().every((b) => b.textContent.endsWith(" EN"))).toBe(true);
  });

  it("asks as many questions as chosen, all different, in random order", async () => {
    renderQuiz();
    fireEvent.click(await screen.findByRole("radio", { name: /Toutes \(27\)/ }));
    fireEvent.click(startButton());

    const asked = new Set<string>();
    for (let i = 1; i <= 27; i += 1) {
      expect(screen.getByText(`Question ${String(i)} sur 27`)).toBeInTheDocument();
      asked.add(askedSign().code);
      answerRight();
      fireEvent.click(
        screen.getByRole("button", { name: i === 27 ? fr.signs.quiz.finish : fr.signs.quiz.next }),
      );
    }
    expect(asked.size).toBe(27);
    expect(screen.getByText("27 sur 27")).toBeInTheDocument();
  });

  it("plays a round: right and wrong answers, then the score and the signs to review", async () => {
    renderQuiz();
    fireEvent.click(await screen.findByRole("checkbox", { name: /Signaux de danger \(test\)/ }));
    fireEvent.click(startButton());

    expect(screen.getByText("Question 1 sur 10")).toBeInTheDocument();
    expect(options()).toHaveLength(4);
    answerRight();
    expect(screen.getByText(fr.signs.quiz.correct)).toBeInTheDocument();
    expect(screen.getByText("Score : 1")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.next }));

    const missed = askedSign();
    answerWrong();
    expect(screen.getByText(fr.signs.quiz.wrong)).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: `${fr.signs.quiz.seeSign} (${missed.code})` }),
    ).toHaveAttribute("href", `/fr/signs/a/${missed.slug}`);
    fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.next }));

    for (let i = 3; i <= 10; i += 1) {
      answerRight();
      fireEvent.click(
        screen.getByRole("button", { name: i === 10 ? fr.signs.quiz.finish : fr.signs.quiz.next }),
      );
    }

    expect(screen.getByText("9 sur 10")).toBeInTheDocument();
    const review = screen.getByRole("region", { name: fr.signs.quiz.mistakes });
    expect(within(review).getByRole("link")).toHaveAttribute("href", `/fr/signs/a/${missed.slug}`);

    fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.playAgain }));
    expect(screen.getByText("Question 1 sur 10")).toBeInTheDocument();
  });

  describe("countdown", () => {
    it("shows the right answer when time runs out, and counts it as wrong", async () => {
      renderQuiz();
      await screen.findByRole("heading", { name: fr.signs.quiz.title });
      vi.useFakeTimers();
      fireEvent.click(startButton());

      expect(screen.getByRole("timer")).toHaveAccessibleName("Temps restant : 15 secondes");
      act(() => {
        vi.advanceTimersByTime(10_000);
      });
      expect(screen.getByRole("timer")).toHaveAccessibleName("Temps restant : 5 secondes");
      expect(options().every((b) => !(b as HTMLButtonElement).disabled)).toBe(true);

      const missed = askedSign();
      act(() => {
        vi.advanceTimersByTime(5_000);
      });
      expect(screen.getByText(`⏱ ${fr.signs.quiz.timeUp}`)).toBeInTheDocument();
      expect(screen.getAllByText(missed.name).length).toBeGreaterThan(0);
      expect(options().every((b) => (b as HTMLButtonElement).disabled)).toBe(true);
      expect(screen.getByText("Score : 0")).toBeInTheDocument();

      // The next question starts a fresh 15 seconds.
      fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.next }));
      expect(screen.getByRole("timer")).toHaveAccessibleName("Temps restant : 15 secondes");
    });

    it("stops once the question is answered", async () => {
      renderQuiz();
      await screen.findByRole("heading", { name: fr.signs.quiz.title });
      vi.useFakeTimers();
      fireEvent.click(startButton());

      answerRight();
      act(() => {
        vi.advanceTimersByTime(30_000);
      });
      expect(screen.getByText(fr.signs.quiz.correct)).toBeInTheDocument();
      expect(screen.getByText("Score : 1")).toBeInTheDocument();
    });

    it("can be switched off, and the choice is remembered", async () => {
      renderQuiz();
      await screen.findByRole("heading", { name: fr.signs.quiz.title });
      fireEvent.click(timerSwitch());
      expect(timerSwitch()).not.toBeChecked();
      expect(localStorage.getItem("vroomie.signQuiz.timer")).toBe("off");

      vi.useFakeTimers();
      fireEvent.click(startButton());
      expect(screen.queryByRole("timer")).not.toBeInTheDocument();
      act(() => {
        vi.advanceTimersByTime(60_000);
      });
      expect(screen.queryByText(`⏱ ${fr.signs.quiz.timeUp}`)).not.toBeInTheDocument();
      expect(options().every((b) => !(b as HTMLButtonElement).disabled)).toBe(true);
    });

    it("marks timed-out signs in the review list", async () => {
      renderQuiz();
      fireEvent.click(
        await screen.findByRole("checkbox", { name: /Signaux d'interdiction \(test\)/ }),
      );
      vi.useFakeTimers();
      fireEvent.click(startButton());

      act(() => {
        vi.advanceTimersByTime(15_000);
      });
      fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.next }));
      answerRight();
      fireEvent.click(screen.getByRole("button", { name: fr.signs.quiz.finish }));

      expect(screen.getByText("1 sur 2")).toBeInTheDocument();
      const review = screen.getByRole("region", { name: fr.signs.quiz.mistakes });
      expect(within(review).getByText(`⏱ ${fr.signs.quiz.timedOut}`)).toBeInTheDocument();
    });
  });
});
