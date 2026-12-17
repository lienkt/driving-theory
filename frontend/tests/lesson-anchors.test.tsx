import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet, useParams } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "~/features/navigation/AppShell";
import { fallbackAnchor } from "~/features/navigation/useAnchorInAddress";
import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import { markdownAnchors, markdownBlocks, markdownHeadings, sectionAnchor } from "~/lib/markdown";
import LessonPage from "~/routes/lesson";

import { chapters } from "./fixtures";

describe("anchors that are the same in every language", () => {
  const english = [
    "## Art. 2 — Definitions",
    "### Brussels-Capital Region",
    "2.11. The term level crossing …",
    "2.12. The term built-up area …",
    "### Flemish Region",
    "2.12. The term built-up area …",
    "## Art. 7bis — Personal mobility devices",
    "(10.1.1° Every driver …",
    "(2.15.1.) (Former Art. 2.14.) The term cycle …",
    "2° Not an anchor.",
    "11. Not an anchor either.",
  ].join("\n\n");

  it("names articles, the headings under them and numbered paragraphs", () => {
    expect(markdownAnchors(english)).toEqual([
      "art-2",
      "art-2-1",
      "2.11",
      "2.12",
      "art-2-2",
      "2.12-2",
      "art-7bis",
      "10.1",
      "2.15.1",
    ]);
  });

  it("gives the French text, and Dutch headings without a topic, the same anchors", () => {
    const french =
      "## Art. 2 — Définitions\n\n### Région de Bruxelles-Capitale\n\n2.12. Le terme …";
    expect(markdownAnchors(french)).toEqual(["art-2", "art-2-1", "2.12"]);
    expect(markdownHeadings("## Art. 7bis\n\nTekst.")[0]?.id).toBe("art-7bis");
    expect(sectionAnchor("Art. 68 — Signaux d'interdiction")).toBe("art-68");
    expect(sectionAnchor("Art. 59/1 — Parking")).toBe("art-59-1");
  });

  it("puts the id on the paragraph itself", () => {
    const block = markdownBlocks("2.12. Built-up area.")[0];
    expect(block).toEqual({ kind: "paragraph", text: "2.12. Built-up area.", id: "2.12" });
  });

  it("falls back to the nearest anchor the other language has", () => {
    const ids = ["art-2", "art-2-1", "2.12", "art-59", "10.1"];
    expect(fallbackAnchor("2.12-2", ids)).toBe("2.12");
    expect(fallbackAnchor("10.1.3", ids)).toBe("10.1");
    expect(fallbackAnchor("59.19", ids)).toBe("art-59");
    expect(fallbackAnchor("art-2-2", ids)).toBe("art-2");
    expect(fallbackAnchor("art-3", ids)).toBeNull();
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

function Layout() {
  const { lang } = useParams();
  return (
    <AppShell lang={isLanguage(lang) ? lang : "en"} chapters={chapters}>
      <Outlet />
    </AppShell>
  );
}

const bodies = {
  en: "## Art. 2 — Definitions\n\n2.11. Level crossing.\n\n2.12. Built-up area.\n\n### Flemish Region\n\n2.12. Built-up area, again.",
  // The French test text has no second 2.12, like the few paragraphs Dutch numbers differently.
  fr: "## Art. 2 — Définitions\n\n2.11. Passage à niveau.\n\n2.12. Agglomération.",
};

const lesson = (lang: "en" | "fr") => ({
  slug: "limits",
  position: 1,
  title: lang === "fr" ? "Les limites" : "Limits",
  metaDescription: "",
  bodyMd: bodies[lang],
  regions: [],
  contentLang: lang,
  availableLangs: ["en", "fr"],
  chapter: { slug: "speed", title: lang === "fr" ? "La vitesse" : "Speed" },
  lawReferences: [],
});

function renderLesson(path: string) {
  // The hook reads and writes the real address; the stub's router keeps its own.
  window.history.replaceState(null, "", path);
  const Stub = createRoutesStub([
    {
      path: "/:lang",
      Component: Root,
      children: [
        {
          Component: Layout,
          children: [
            {
              path: ":chapter/:lesson",
              id: "routes/lesson",
              Component: LessonPage as never,
              loader: ({ params }) => ({
                lang: params.lang,
                lesson: lesson(params.lang === "fr" ? "fr" : "en"),
              }),
            },
          ],
        },
      ],
    },
  ]);
  render(<Stub initialEntries={[path.split("#")[0] ?? path]} />);
}

// The address changes 200 ms after scrolling stops; leave room on a busy machine.
const SETTLED = { timeout: 3000 };

describe("the address follows the reader", () => {
  // Where each anchor's top is on screen; the reading line is 140 px from the top.
  let tops: Record<string, number> = {};
  const scrollIntoView = vi.fn();

  beforeEach(() => {
    tops = {};
    vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (
      this: HTMLElement,
    ) {
      return { top: tops[this.id] ?? 5000 } as DOMRect;
    });
    Element.prototype.scrollIntoView = scrollIntoView;
  });

  afterEach(() => {
    vi.restoreAllMocks();
    scrollIntoView.mockReset();
    window.history.replaceState(null, "", "/");
  });

  it("writes the paragraph being read into the address, and the language links carry it", async () => {
    renderLesson("/en/speed/limits");
    expect(await screen.findByRole("heading", { level: 1, name: "Limits" })).toBeVisible();

    tops = { "art-2": -400, "2.11": -200, "2.12": 120, "art-2-1": 600 };
    fireEvent.scroll(window);
    await waitFor(() => {
      expect(window.location.hash).toBe("#2.12");
    }, SETTLED);
    expect(window.location.pathname).toBe("/en/speed/limits");
    expect(screen.getByRole("link", { name: "Français" })).toHaveAttribute(
      "href",
      "/fr/speed/limits#2.12",
    );

    // Back at the top: no anchor.
    tops = { "art-2": 300, "2.11": 400, "2.12": 500, "art-2-1": 600 };
    fireEvent.scroll(window);
    await waitFor(() => {
      expect(window.location.hash).toBe("");
    }, SETTLED);
    expect(screen.getByRole("link", { name: "Français" })).toHaveAttribute(
      "href",
      "/fr/speed/limits",
    );
  });

  it("opens the nearest paragraph when the other language lacks the anchor", async () => {
    renderLesson("/fr/speed/limits#2.12-2");
    expect(await screen.findByRole("heading", { level: 1, name: "Les limites" })).toBeVisible();

    await waitFor(() => {
      expect(window.location.hash).toBe("#2.12");
    }, SETTLED);
    expect(scrollIntoView.mock.contexts[0]).toBe(screen.getByText("Agglomération.").closest("p"));
  });
});
