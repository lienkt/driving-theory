import { render, screen, within } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { getI18n } from "~/i18n";
import fr from "~/i18n/locales/fr.json";
import type { SignCategoryDetail, SignDetail } from "~/lib/api-types";
import SignPage, { loader, meta } from "~/routes/sign";
import SignCategoryPage from "~/routes/sign-category";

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
    expect(screen.getByText("Dessin : ce site, licence CC0-1.0.")).toBeInTheDocument();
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

describe("sign category page (Phase 8d)", () => {
  it("lists the signs and the panels allowed under all of them", async () => {
    const detail: SignCategoryDetail = {
      ...category,
      kind: "prohibition",
      description: null,
      contentLang: "fr",
      availableLangs: ["en", "fr", "nl"],
      signs: [ref("C43", "c", "Limite (test)"), ref("C45", "c")],
      panels: c45.panels,
    };
    renderAt("/fr/signs/c", "/:lang/signs/:category", SignCategoryPage as never, {
      lang: "fr",
      category: detail,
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
});
