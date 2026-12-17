import { render, screen, within } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet, useParams } from "react-router";
import { describe, expect, it } from "vitest";

import { AppShell } from "~/features/navigation/AppShell";
import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import LessonPage from "~/routes/lesson";
import OfficialTextPage from "~/routes/official-text";

import { chapters } from "./fixtures";

// Like root.tsx: the i18n instance follows the URL's language.
function Root() {
  const { lang } = useParams();
  return (
    <I18nextProvider i18n={getI18n(isLanguage(lang) ? lang : "en")}>
      <AppShell lang={isLanguage(lang) ? lang : "en"} chapters={chapters}>
        <Outlet />
      </AppShell>
    </I18nextProvider>
  );
}

const lawReference = {
  act: "code-1975",
  key: "code-1975:art-11",
  article: "Art. 11",
  heading: null,
  url: "https://example.test/art-11",
  urlLang: "fr",
  verified: false,
};

function renderAt(path: string) {
  const Stub = createRoutesStub([
    {
      path: "/:lang",
      Component: Root,
      children: [
        { path: "official-text", Component: OfficialTextPage as never },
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
              bodyMd: "## Art. 11 — Speed\n\n11.1. Text.",
              regions: [],
              contentLang: "en",
              availableLangs: ["en"],
              chapter: { slug: "speed", title: "Speed" },
              lawReferences: [lawReference],
            },
            signs: {},
          }),
        },
      ],
    },
  ]);
  render(<Stub initialEntries={[path]} />);
}

describe("the official text page", () => {
  it("shows the whole 1975 code on its own page", async () => {
    renderAt("/en/official-text");

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Full official text of the 1975 road code",
      }),
    ).toBeInTheDocument();
    expect(screen.getByTitle(/Complete official legal text/)).toHaveAttribute(
      "src",
      "/law/code-1975/official-fr.html",
    );
  });

  it("has its own entry in the menu, after the chapters", async () => {
    renderAt("/en/official-text");

    const menu = await screen.findByRole("navigation", { name: "Chapters" });
    const entry = within(menu).getByRole("link", { name: "Official law text (1975)" });
    expect(entry).toHaveAttribute("href", "/en/official-text");
    expect(entry).toHaveAttribute("aria-current", "page");
  });

  it("is no longer inside a lesson, which links to it instead", async () => {
    renderAt("/en/speed/limits");

    await screen.findByRole("heading", { level: 1, name: "Limits" });
    expect(screen.queryByTitle(/Complete official legal text/)).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("main")).getByRole("link", { name: /Read the full official text/ }),
    ).toHaveAttribute("href", "/en/official-text");
  });
});
