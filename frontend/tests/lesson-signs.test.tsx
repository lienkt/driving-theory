import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet, useParams } from "react-router";
import { describe, expect, it } from "vitest";

import { LESSON_SIGN_CODES } from "~/features/signs/lesson-sign-codes";
import { loadLessonSigns, mentionedSignCodes } from "~/features/signs/lesson-signs";
import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import type { createApiClient } from "~/lib/api";
import { findSignMentions } from "~/lib/sign-mentions";
import LessonPage from "~/routes/lesson";

const codes = (text: string) => findSignMentions(text).map((mention) => mention.code);

describe("finding the signs a lesson mentions", () => {
  it("finds a code after a word for a sign, in every language", () => {
    expect(codes("Drivers must follow sign F19 here.")).toEqual(["F19"]);
    expect(codes("le signal C43 portant la mention 50")).toEqual(["C43"]);
    expect(codes("aangeduid door het verkeersbord D9 volgen")).toEqual(["D9"]);
    expect(codes("được chỉ dẫn bằng biển báo giao thông D9")).toEqual(["D9"]);
    expect(codes("Le signal de priorité B23 ne peut")).toEqual(["B23"]);
    expect(codes("an additional panel of model M.2.")).toEqual(["M2"]);
  });

  it("follows lists that start with a sign word", () => {
    expect(codes("indicated by signs F1, F1a or F1b and the exits")).toEqual(["F1", "F1a", "F1b"]);
    expect(codes("panels M2 to M5 supplement signs C1 and F19")).toEqual(["M2", "M5", "C1", "F19"]);
    expect(codes("by sign D9 (or D10), a shoulder")).toEqual(["D9", "D10"]);
  });

  it("finds codes that can only be signs without a sign word", () => {
    expect(
      codes(
        'các biển C5 kèm biển phụ " Trừ 2+ " hoặc " 3+ ", F17 và F18, 72.5 và 72.6, 25.1, 2° và 6°',
      ),
    ).toEqual(["C5", "F17", "F18"]);
    expect(codes("may be included in a sign of type E9.")).toEqual(["E9"]);
    expect(codes("F45b: dead end, except for pedestrians")).toEqual(["F45b"]);
  });

  it("finds the first code of a sign-list entry, even one that is also a category", () => {
    expect(codes("M 1 to M 10")).toEqual(["M1", "M10"]);
    expect(codes("C 1")).toEqual(["C1"]);
  });

  it("leaves road numbers alone", () => {
    expect(codes("Take the motorway E40 to Ghent.")).toEqual([]);
    expect(codes("sur l'autoroute E411")).toEqual([]);
    expect(codes("trên đường cao tốc E40")).toEqual([]);
  });

  it("leaves licence and vehicle categories alone", () => {
    expect(codes("drivers of vehicles of categories C1, C1+E, D1 and D1+E")).toEqual([]);
    expect(codes("vehicle categories M1, N2 and O3. Sign C3 applies.")).toEqual(["C3"]);
    expect(codes("See MB 09/12/1975, p. 15687")).toEqual([]);
  });

  it("finds the code lines of the sign list, as written", () => {
    expect(findSignMentions("F 19")).toEqual([{ start: 0, end: 4, text: "F 19", code: "F19" }]);
    expect(codes("(F77")).toEqual(["F77"]);
  });

  it("only opens catalogue signs whose 2024 meaning is the 1975 one", () => {
    expect(LESSON_SIGN_CODES.get("F19")).toBe("F19");
    // 1975 M5 exempts cyclists; 2024 M5 is a distance panel. 1975 C31 bans a turn.
    expect(LESSON_SIGN_CODES.has("M5")).toBe(false);
    expect(LESSON_SIGN_CODES.has("C31")).toBe(false);
  });
});

describe("loading the lesson's signs", () => {
  const body = "## Art. 2 — Definitions\n\nBy sign **F19** or sign M5.\n\nCategory C1 licence.";

  it("collects the codes of every paragraph, also in bold", () => {
    expect([...mentionedSignCodes(body)]).toEqual(["F19", "M5"]);
  });

  it("fetches only the categories it needs and keeps the matched signs", async () => {
    const requests: string[] = [];
    const respond = (data: unknown) => ({ data, response: new Response(null, { status: 200 }) });
    const api = {
      GET: (path: string, options: { params: { path?: { category: string } } }) => {
        const category = options.params.path?.category;
        requests.push(category ? `${path}:${category}` : path);
        if (!category) {
          return Promise.resolve(
            respond({
              categories: [
                { code: "E", slug: "e" },
                { code: "F", slug: "f" },
              ],
            }),
          );
        }
        return Promise.resolve(
          respond({
            name: "Information signs",
            signs: [
              { code: "F19", name: "One-way street", slug: "f19", categorySlug: "f" },
              { code: "F21", name: "Passing on either side", slug: "f21", categorySlug: "f" },
            ],
          }),
        );
      },
    } as unknown as ReturnType<typeof createApiClient>;

    expect(await loadLessonSigns(api, "en", body)).toEqual({
      F19: {
        code: "F19",
        name: "One-way street",
        imagePath: null,
        slug: "f19",
        categorySlug: "f",
        categoryName: "Information signs",
      },
    });
    expect(requests).toEqual(["/api/v1/signs", "/api/v1/signs/{category}:f"]);
  });
});

// Like root.tsx: the i18n instance follows the URL's language.
function Root() {
  const { lang } = useParams();
  return (
    <I18nextProvider i18n={getI18n(isLanguage(lang) ? lang : "en")}>
      <Outlet />
    </I18nextProvider>
  );
}

function renderLesson() {
  const Stub = createRoutesStub([
    {
      path: "/:lang",
      Component: Root,
      children: [
        {
          path: ":chapter/:lesson",
          Component: LessonPage as never,
          loader: () => ({
            lang: "en",
            lesson: {
              slug: "limits",
              position: 1,
              title: "Limits",
              metaDescription: "",
              bodyMd:
                "## Art. 7 — Rules\n\n7.1. Follow sign F19. Licence category C1.\n\n7.2. Panels M2 to M5 apply.",
              regions: [],
              contentLang: "en",
              availableLangs: ["en"],
              chapter: { slug: "speed", title: "Speed" },
              lawReferences: [],
            },
            signs: {
              F19: {
                code: "F19",
                name: "One-way street",
                imagePath: null,
                slug: "f19",
                categorySlug: "f",
                categoryName: "Information signs",
              },
            },
          }),
        },
      ],
    },
  ]);
  render(<Stub initialEntries={["/en/speed/limits"]} />);
}

describe("sign codes in a lesson", () => {
  it("opens the sign in a popup over the lesson", async () => {
    const user = userEvent.setup();
    renderLesson();

    const code = await screen.findByRole("button", { name: "F19" });
    expect(screen.queryByRole("button", { name: "C1" })).not.toBeInTheDocument();
    await user.click(code);

    const dialog = screen.getByRole("dialog", { name: "One-way street" });
    expect(within(dialog).getByText("Information signs")).toBeInTheDocument();
    expect(within(dialog).getByText(/new Highway Code \(2024\)/)).toBeInTheDocument();
    expect(
      within(dialog).getByRole("link", { name: "Open in the road signs section" }),
    ).toHaveAttribute("href", "/en/signs/f/f19");
    // Still on the lesson, under the popup.
    expect(screen.getByRole("heading", { level: 1, name: "Limits" })).toBeInTheDocument();

    await user.click(within(dialog).getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("says when the system has no matching sign", async () => {
    const user = userEvent.setup();
    renderLesson();

    await user.click(await screen.findByRole("button", { name: "M2" }));
    const dialog = screen.getByRole("dialog", { name: "Sign M2" });
    expect(within(dialog).getByText("This sign isn't available in the system yet.")).toBeVisible();
    expect(within(dialog).queryByRole("link")).not.toBeInTheDocument();
  });
});
