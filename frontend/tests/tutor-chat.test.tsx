import { fireEvent, render, screen } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { getI18n } from "~/i18n";
import en from "~/i18n/locales/en.json";
import type { components } from "~/api/schema";
import { TutorChat } from "~/features/tutor/TutorChat";

type TutorAnswer = components["schemas"]["TutorAnswer"];

const api = vi.hoisted(() => ({ POST: vi.fn() }));
vi.mock("~/lib/api", () => ({ createApiClient: () => api }));

function renderChat() {
  render(
    <I18nextProvider i18n={getI18n("en")}>
      <TutorChat lang="en" />
    </I18nextProvider>,
  );
}

describe("driving tutor chat", () => {
  beforeEach(() => {
    api.POST.mockReset();
  });

  it("submits a question and displays its validated lesson citation", async () => {
    const answer: TutorAnswer = {
      answer: "Give way to traffic from the right [Source 1].",
      language: "en",
      confidence: "medium",
      hasSufficientContext: true,
      sources: [
        {
          title: "Priority rules",
          sourceType: "lesson",
          legalArticle: "12",
          legalArticleVerified: false,
          contentId: "title-2/priority-and-manoeuvres",
          sourceUrl: "https://www.ejustice.just.fgov.be/eli/arrete/1975/12/01/1975120109/justel",
          navigationUrl: "/en/title-2/priority-and-manoeuvres",
          language: "en",
        },
      ],
    };
    api.POST.mockResolvedValue({ data: answer, response: new Response(null, { status: 200 }) });
    renderChat();

    const launcher = screen.getByRole("button", { name: en.tutor.open });
    expect(launcher).toHaveClass("tutor-chat-launcher-attention");
    fireEvent.click(launcher);
    const openLauncher = screen
      .getAllByRole("button", { name: en.tutor.close })
      .find((button) => button.classList.contains("tutor-chat-launcher"));
    expect(openLauncher).not.toHaveClass("tutor-chat-launcher-attention");
    fireEvent.click(screen.getByRole("button", { name: en.tutor.examplePriority }));

    expect(await screen.findByText(answer.answer)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Priority rules" })).toHaveAttribute(
      "href",
      "/en/title-2/priority-and-manoeuvres",
    );
    expect(screen.getByRole("link", { name: en.tutor.officialText })).toHaveAttribute(
      "href",
      "https://www.ejustice.just.fgov.be/eli/arrete/1975/12/01/1975120109/justel",
    );
    expect(screen.getByText(new RegExp(en.tutor.articleUnverified))).toBeInTheDocument();
    expect(api.POST).toHaveBeenCalledWith("/api/v1/tutor/ask", {
      body: {
        question: en.tutor.examplePriority,
        language: "en",
        history: [],
      },
    });
  });

  it("shows the localized no-evidence response without inventing a source", async () => {
    api.POST.mockResolvedValue({
      data: {
        answer: "",
        language: "en",
        confidence: "low",
        hasSufficientContext: false,
        sources: [],
      } satisfies TutorAnswer,
      response: new Response(null, { status: 200 }),
    });
    renderChat();

    fireEvent.click(screen.getByRole("button", { name: en.tutor.open }));
    fireEvent.click(screen.getByRole("button", { name: en.tutor.examplePriority }));

    expect(await screen.findByText(en.tutor.insufficient)).toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });
});
