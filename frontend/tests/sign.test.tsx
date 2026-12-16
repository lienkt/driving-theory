import { fireEvent, render, screen, within } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { resetSwipeHintForTests } from "~/features/signs/swipe";
import { getI18n } from "~/i18n";
import fr from "~/i18n/locales/fr.json";
import type { SignCatalogue, SignCategoryDetail, SignDetail } from "~/lib/api-types";
import SignPage, { loader, meta } from "~/routes/sign";
import SignCategoryPage, { loader as categoryLoader } from "~/routes/sign-category";

// Placeholder test data shaped like the API responses; not real sign content.
const law = {
  key: "code-test:art-66",
  act: "Code test",
  article: "Art. 66",
  heading: "Interdictions",
  verified: false,
  url: "https://example.invalid/fr",
  urlLang: "fr" as const,
};
const ref = (code: string, category: string, name: string | null = null) => ({
  code,
  slug: code.toLowerCase().replaceAll(".", "-"),
  categorySlug: category,
  name,
});
const category = { slug: "c", code: "C", name: "Signaux d'interdiction" };

const c45: SignDetail = {
  code: "C45",
  slug: "c45",
  name: null,
  meaningMd: null,
  isOfficialCode: true,
  verified: false,
  contentLang: "fr",
  availableLangs: ["en", "fr", "nl"],
  category,
  images: [],
  lawReferences: [{ role: "defines", link: law }],
  lesson: null,
  ends: [ref("C43", "c", "Limite (test)")],
  endedBy: [],
  composedOf: [],
  partOf: [],
  similarTo: [],
  panels: [{ panel: ref("M33-P.2", "m"), effect: "vehicle_category", sign: null, category }],
  panelFor: [],
};

const api = vi.hoisted(() => ({ GET: vi.fn() }));
vi.mock("~/lib/api", () => ({ createApiClient: () => api }));

function renderAt(path: string, pattern: string, Component: () => React.ReactNode, data: unknown) {
  const Stub = createRoutesStub([{ path: pattern, Component, loader: () => data }]);
  render(
    <I18nextProvider i18n={getI18n("fr")}>
      <Stub initialEntries={[path]} />
    </I18nextProvider>,
  );
}

const renderSign = (sign: SignDetail) => {
  renderAt("/fr/signs/c/c45", "/:lang/signs/:category/:sign", SignPage as never, {
    lang: "fr",
    sign,
  });
};

describe("sign page (Phase 8d)", () => {
  beforeEach(() => {
    api.GET.mockReset();
  });

  it("shows a sign without a name by its code, with its law text and relations", async () => {
    renderSign(c45);

    expect(await screen.findByRole("heading", { level: 1, name: "Signal C45" })).toBeVisible();
    expect(screen.getByText(fr.signs.noName)).toBeInTheDocument();
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Art. 66 – Interdictions" })).toHaveAttribute(
      "href",
      "https://example.invalid/fr",
    );
    expect(screen.getByRole("link", { name: "Signaux d'interdiction" })).toHaveAttribute(
      "href",
      "/fr/signs/c",
    );
    const related = screen.getByRole("region", { name: fr.signs.related });
    expect(within(related).getByText(fr.signs.ends)).toBeInTheDocument();
    // Without a picture, the link starts with the placeholder's label (code + "missing").
    expect(
      within(related).getByRole("link", {
        name: `C43: ${fr.signs.illustrationMissing} Limite (test)`,
      }),
    ).toHaveAttribute("href", "/fr/signs/c/c43");
    const panels = screen.getByRole("region", { name: fr.signs.panels });
    expect(
      within(panels).getByRole("link", {
        name: `M33-P.2: ${fr.signs.illustrationMissing} ${fr.signs.unnamed}`,
      }),
    ).toHaveAttribute("href", "/fr/signs/m/m33-p-2");
    expect(within(panels).getByText(fr.signs.effect.vehicle_category)).toBeInTheDocument();
  });

  it('opens our lesson section from "Defined in" when the category has one', async () => {
    renderSign({
      ...c45,
      lawReferences: [
        { role: "defines", link: law },
        { role: "cited", link: { ...law, key: "code-test:art-70", article: "Art. 70" } },
      ],
      lesson: {
        chapterSlug: "title-test",
        lessonSlug: "signaux",
        title: "Signaux (test)",
        section: "Art. 68 — Signaux d'interdiction",
        contentLang: "fr",
      },
    });

    // On our site, same tab, at the section's anchor (the lesson page's heading id).
    const defined = await screen.findByRole("link", { name: "Art. 66 – Interdictions" });
    expect(defined).toHaveAttribute("href", "/fr/title-test/signaux#art-68-signaux-d-interdiction");
    expect(defined).not.toHaveAttribute("target");
    // Other provisions still link to the official text.
    expect(screen.getByRole("link", { name: "Art. 70 – Interdictions" })).toHaveAttribute(
      "href",
      "https://example.invalid/fr",
    );
  });

  it("shows the name, the meaning and the fallback notice", async () => {
    renderSign({
      ...c45,
      name: "Fin (test)",
      meaningMd: "Texte **gras**.",
      contentLang: "en",
      isOfficialCode: false,
    });

    expect(await screen.findByRole("heading", { level: 1, name: "Fin (test)" })).toBeVisible();
    expect(screen.getByRole("note")).toHaveTextContent(fr.fallback.notice);
    expect(screen.getByText("gras").tagName).toBe("STRONG");
    expect(screen.getByText(fr.signs.ownCode)).toBeInTheDocument();
    expect(screen.queryByText(fr.signs.noName)).not.toBeInTheDocument();
  });

  it("shows the images with who drew them", async () => {
    const own = {
      variant: "default",
      value: "50",
      source: "own" as const,
      sourceUrl: null,
      author: null,
      license: "CC0-1.0",
      licenseUrl: null,
    };
    renderSign({
      ...c45,
      code: "C43",
      slug: "c43",
      name: "Limite (test)",
      images: [
        { ...own, path: "code-test/C/C43-50.svg" },
        {
          ...own,
          path: "code-test/C/C43-70.svg",
          variant: "70",
          value: "70",
          source: "wikimedia_commons",
          sourceUrl: "https://commons.wikimedia.org/wiki/File:Example.svg",
          author: "Someone",
          license: "CC-BY-SA-4.0",
        },
      ],
    });

    expect(await screen.findByAltText("C43 – Limite (test), avec 50")).toHaveAttribute(
      "src",
      "/sign-images/code-test/C/C43-50.svg",
    );
    expect(screen.getByAltText("C43 – Limite (test), avec 70")).toHaveAttribute(
      "src",
      "/sign-images/code-test/C/C43-70.svg",
    );
    // Our own drawing gets no credit line; the outside image does.
    expect(screen.queryByText(/licence CC0-1.0/)).not.toBeInTheDocument();
    expect(screen.getByText(/Image : Someone, licence CC-BY-SA-4.0/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "source" })).toHaveAttribute(
      "href",
      "https://commons.wikimedia.org/wiki/File:Example.svg",
    );
  });

  it("shows a related sign by its picture once it has one", async () => {
    renderSign({
      ...c45,
      ends: [{ ...ref("C43", "c", "Limite (test)"), imagePath: "code-test/C/C43-50.svg" }],
    });
    const link = await screen.findByRole("link", { name: "C43 Limite (test)" });
    expect(link.querySelector("img")).toHaveAttribute("src", "/sign-images/code-test/C/C43-50.svg");
  });

  it("loads the sign from its category and slug", async () => {
    api.GET.mockResolvedValue({ data: c45, response: new Response(null, { status: 200 }) });

    await expect(
      loader({ params: { lang: "nl", category: "c", sign: "c45" } } as never),
    ).resolves.toEqual({ lang: "nl", sign: c45 });
    expect(api.GET).toHaveBeenCalledWith("/api/v1/signs/{category}/{sign}", {
      params: { path: { category: "c", sign: "c45" }, query: { lang: "nl" } },
    });
  });

  it("titles the page with the code and, once written, the name", () => {
    const tags = (sign: SignDetail) =>
      meta({ loaderData: { lang: "fr", sign } } as unknown as Parameters<typeof meta>[0]);
    expect(tags(c45)).toContainEqual({ title: "Signal C45 – Vroomie" });
    expect(tags({ ...c45, name: "Fin" })).toContainEqual({
      title: "C45 – Fin – Vroomie",
    });
  });
});

const detail: SignCategoryDetail = {
  ...category,
  kind: "prohibition",
  description: null,
  contentLang: "fr",
  availableLangs: ["en", "fr", "nl"],
  signs: [ref("C43", "c", "Limite (test)"), ref("C45", "c"), ref("C46", "c", "Fin (test)")],
  panels: c45.panels,
};
const summary = (code: string, name: string): SignCatalogue["categories"][number] => ({
  slug: code.toLowerCase(),
  code,
  kind: "prohibition",
  name,
  signCount: 1,
  position: 0,
  contentLang: "fr",
});
const categories = [
  summary("B", "Priorité (test)"),
  summary("C", category.name),
  summary("D", "Obligation (test)"),
];

describe("sign category page (Phase 8d)", () => {
  beforeEach(() => {
    api.GET.mockReset();
  });

  it("lists the signs and the panels allowed under all of them", async () => {
    renderAt("/fr/signs/c", "/:lang/signs/:category", SignCategoryPage as never, {
      lang: "fr",
      category: detail,
      categories,
    });

    expect(
      await screen.findByRole("heading", { level: 1, name: "Signaux d'interdiction" }),
    ).toBeVisible();
    expect(
      screen.getByRole("link", {
        name: `C45: ${fr.signs.illustrationMissing} ${fr.signs.unnamed}`,
      }),
    ).toHaveAttribute("href", "/fr/signs/c/c45");
    expect(screen.getByRole("region", { name: fr.signs.categoryPanels })).toBeInTheDocument();
  });

  it("links to the previous and next category, at the top and at the bottom", async () => {
    renderAt("/fr/signs/c", "/:lang/signs/:category", SignCategoryPage as never, {
      lang: "fr",
      category: detail,
      categories,
    });

    const pagers = await screen.findAllByRole("navigation", { name: fr.signs.pager.categories });
    expect(pagers).toHaveLength(2);
    for (const pager of pagers) {
      // Plain arrow buttons: named for screen readers, without the categories' names.
      expect(
        within(pager).getByRole("link", { name: fr.signs.pager.previousCategory }),
      ).toHaveAttribute("href", "/fr/signs/b");
      expect(
        within(pager).getByRole("link", { name: fr.signs.pager.nextCategory }),
      ).toHaveAttribute("href", "/fr/signs/d");
      expect(pager).not.toHaveTextContent("Priorité (test)");
    }
  });

  it("greys out the previous arrow on the first category", async () => {
    renderAt("/fr/signs/b", "/:lang/signs/:category", SignCategoryPage as never, {
      lang: "fr",
      category: { ...detail, slug: "b", code: "B" },
      categories,
    });

    for (const pager of await screen.findAllByRole("navigation", {
      name: fr.signs.pager.categories,
    })) {
      // The previous arrow is greyed out, not a link; the next one goes to C.
      const previous = within(pager).getByRole("link", { name: fr.signs.pager.previousCategory });
      expect(previous).toHaveAttribute("aria-disabled", "true");
      expect(previous).not.toHaveAttribute("href");
      expect(
        within(pager).getByRole("link", { name: fr.signs.pager.nextCategory }),
      ).toHaveAttribute("href", "/fr/signs/c");
    }
  });

  it("loads the category and the order of all categories", async () => {
    const catalogue = { contentLang: "nl", availableLangs: ["nl"], categories };
    api.GET.mockImplementation((path: string) =>
      Promise.resolve({
        data: path === "/api/v1/signs" ? catalogue : detail,
        response: new Response(null, { status: 200 }),
      }),
    );

    await expect(
      categoryLoader({ params: { lang: "nl", category: "c" } } as never),
    ).resolves.toEqual({ lang: "nl", category: detail, categories });
    expect(api.GET).toHaveBeenCalledWith("/api/v1/signs", { params: { query: { lang: "nl" } } });
  });
});

describe("sign popup over its category page", () => {
  const signs: Record<string, SignDetail> = Object.fromEntries(
    detail.signs.map((s) => [s.slug, { ...c45, code: s.code, slug: s.slug, name: s.name }]),
  );

  function renderPopup(path: string) {
    const Stub = createRoutesStub([
      {
        id: "routes/sign-category",
        path: "/:lang/signs/:category",
        Component: SignCategoryPage as never,
        loader: () => ({ lang: "fr", category: detail, categories }),
        children: [
          {
            path: ":sign",
            Component: SignPage as never,
            loader: ({ params }) => ({ lang: "fr", sign: signs[params.sign ?? ""] }),
          },
        ],
      },
    ]);
    render(
      <I18nextProvider i18n={getI18n("fr")}>
        <Stub initialEntries={[path]} />
      </I18nextProvider>,
    );
  }

  it("shows the sign over the category page, with its neighbours in the category", async () => {
    renderPopup("/fr/signs/c/c45");

    const dialog = await screen.findByRole("dialog", { name: "Signal C45" });
    // One <h1> per page: the sign's. The category page behind keeps its title as an <h2>.
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 2, name: "Signaux d'interdiction" })).toBeVisible();
    const pagers = within(dialog).getAllByRole("navigation", { name: fr.signs.pager.signs });
    // Only at the top: the popup has no previous/next bar at the bottom.
    expect(pagers).toHaveLength(1);
    expect(within(dialog).getByText("2 sur 3")).toBeInTheDocument();
    // The sign's code sits on the arrows' row; the "Catégorie C" label is gone.
    expect(within(dialog).getByText("C45")).toBeInTheDocument();
    expect(within(dialog).queryByText("Catégorie C")).not.toBeInTheDocument();
    for (const pager of pagers) {
      // Plain arrow buttons: named for screen readers, without the neighbours' names.
      expect(
        within(pager).getByRole("link", { name: fr.signs.pager.previousSign }),
      ).toHaveAttribute("href", "/fr/signs/c/c43");
      expect(within(pager).getByRole("link", { name: fr.signs.pager.nextSign })).toHaveAttribute(
        "href",
        "/fr/signs/c/c46",
      );
      expect(pager).not.toHaveTextContent("Limite (test)");
    }
    expect(within(dialog).getByRole("link", { name: fr.signs.pager.close })).toHaveAttribute(
      "href",
      "/fr/signs/c",
    );
  });

  it("moves to the next and previous sign with the arrow keys", async () => {
    renderPopup("/fr/signs/c/c45");

    fireEvent.keyDown(await screen.findByRole("dialog", { name: "Signal C45" }), {
      key: "ArrowRight",
    });
    expect(await screen.findByRole("dialog", { name: "Fin (test)" })).toBeInTheDocument();

    fireEvent.keyDown(screen.getByRole("dialog"), { key: "ArrowLeft" });
    expect(await screen.findByRole("dialog", { name: "Signal C45" })).toBeInTheDocument();
  });

  it("stays on the first sign when there is no previous one", async () => {
    renderPopup("/fr/signs/c/c43");

    const dialog = await screen.findByRole("dialog", { name: "Limite (test)" });
    fireEvent.keyDown(dialog, { key: "ArrowLeft" });
    expect(screen.getByRole("dialog", { name: "Limite (test)" })).toBeInTheDocument();
    // At the start of the list the previous arrow is greyed out, not a link.
    expect(within(dialog).getByRole("link", { name: fr.signs.pager.previousSign })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    expect(
      within(dialog).getByRole("link", { name: fr.signs.pager.previousSign }),
    ).not.toHaveAttribute("href");
  });

  /** A finger moving (dx, dy) pixels across the popup's content, in two steps. */
  function swipe(dialog: HTMLElement, dx: number, dy: number, pointerType = "touch") {
    const content = dialog.firstElementChild as HTMLElement;
    const at = (x: number, y: number) => ({
      pointerId: 1,
      pointerType,
      isPrimary: true,
      clientX: 200 + x,
      clientY: 300 + y,
    });
    fireEvent.pointerDown(content, at(0, 0));
    fireEvent.pointerMove(content, at(dx / 2, dy / 2));
    fireEvent.pointerMove(content, at(dx, dy));
    fireEvent.pointerUp(content, at(dx, dy));
  }

  /** Pretend to be a phone (or not): only "(pointer: coarse)" is answered. */
  function touchScreen(isTouch: boolean) {
    vi.stubGlobal("matchMedia", (query: string) => ({
      matches: isTouch && query === "(pointer: coarse)",
    }));
  }

  describe("swiping", () => {
    beforeEach(() => {
      localStorage.clear();
      resetSwipeHintForTests();
    });
    afterEach(() => {
      vi.unstubAllGlobals();
    });

    it("swipes left to the next sign and right to the previous one", async () => {
      renderPopup("/fr/signs/c/c45");

      swipe(await screen.findByRole("dialog", { name: "Signal C45" }), -120, 10);
      expect(await screen.findByRole("dialog", { name: "Fin (test)" })).toBeInTheDocument();

      swipe(screen.getByRole("dialog"), 120, -10);
      expect(await screen.findByRole("dialog", { name: "Signal C45" })).toBeInTheDocument();
    });

    it("ignores scrolling up and down, short swipes and mouse drags", async () => {
      renderPopup("/fr/signs/c/c45");
      const dialog = await screen.findByRole("dialog", { name: "Signal C45" });

      swipe(dialog, -60, 200); // mostly up and down: a scroll
      swipe(dialog, -30, 0); // too short
      swipe(dialog, -120, 0, "mouse"); // a mouse drag selects text
      expect(screen.getByRole("dialog", { name: "Signal C45" })).toBeInTheDocument();
    });

    it("stays on the first sign when swiping back", async () => {
      renderPopup("/fr/signs/c/c43");

      swipe(await screen.findByRole("dialog", { name: "Limite (test)" }), 120, 0);
      expect(screen.getByRole("dialog", { name: "Limite (test)" })).toBeInTheDocument();
    });

    it("shows the hint on touch screens until the first swipe", async () => {
      touchScreen(true);
      renderPopup("/fr/signs/c/c45");

      const dialog = await screen.findByRole("dialog", { name: "Signal C45" });
      expect(within(dialog).getByText(fr.signs.pager.swipeHint)).toBeInTheDocument();

      swipe(dialog, -120, 0);
      expect(await screen.findByRole("dialog", { name: "Fin (test)" })).toBeInTheDocument();
      expect(screen.queryByText(fr.signs.pager.swipeHint)).not.toBeInTheDocument();
    });

    it("never shows the hint with a mouse", async () => {
      touchScreen(false);
      renderPopup("/fr/signs/c/c45");

      await screen.findByRole("dialog", { name: "Signal C45" });
      expect(screen.queryByText(fr.signs.pager.swipeHint)).not.toBeInTheDocument();
    });
  });

  it("goes back to the category page when the popup is closed (Esc)", async () => {
    renderPopup("/fr/signs/c/c45");

    const dialog = await screen.findByRole("dialog", { name: "Signal C45" });
    (dialog as HTMLDialogElement).close();

    // Back on the category page: its title is the <h1> again and the popup is gone.
    expect(
      await screen.findByRole("heading", { level: 1, name: "Signaux d'interdiction" }),
    ).toBeVisible();
    expect(screen.queryByRole("dialog", { hidden: true })).not.toBeInTheDocument();
  });
});
