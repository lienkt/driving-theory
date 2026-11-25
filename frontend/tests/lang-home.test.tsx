import { render, screen } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet } from "react-router";
import { describe, expect, it } from "vitest";

import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import fr from "~/i18n/locales/fr.json";
import LangHome, { meta } from "~/routes/lang-home";
import { LAYOUT_ROUTE_ID } from "~/routes/lang-layout";

import { chapters } from "./fixtures";

describe("home page (T4.7)", () => {
  it("lists the chapters from the layout's data in the URL's language", async () => {
    const Stub = createRoutesStub([
      {
        id: LAYOUT_ROUTE_ID,
        path: "/:lang",
        loader: () => ({ lang: "fr", chapters }),
        Component: () => <Outlet />,
        children: [{ index: true, Component: LangHome }],
      },
    ]);

    render(
      <I18nextProvider i18n={getI18n("fr")}>
        <Stub initialEntries={["/fr"]} />
      </I18nextProvider>,
    );

    expect(
      await screen.findByRole("heading", { level: 1, name: fr.home.heading }),
    ).toBeInTheDocument();
    expect(screen.getByText(fr.home.intro)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Speed/ })).toHaveAttribute("href", "/fr/speed");
    expect(screen.getByText("2 leçons")).toBeInTheDocument();
    expect(screen.getByText("0 leçon")).toBeInTheDocument();
    expect(screen.getByText("3 questions")).toBeInTheDocument();
    expect(screen.getByText("2 chapitres")).toBeInTheDocument();
  });

  it("explains the three steps in the page's language", async () => {
    const Stub = createRoutesStub([
      {
        id: LAYOUT_ROUTE_ID,
        path: "/:lang",
        loader: () => ({ lang: "fr", chapters }),
        Component: () => <Outlet />,
        children: [{ index: true, Component: LangHome }],
      },
    ]);
    render(
      <I18nextProvider i18n={getI18n("fr")}>
        <Stub initialEntries={["/fr"]} />
      </I18nextProvider>,
    );

    const steps = await screen.findByRole("complementary", { name: fr.home.howTitle });
    expect(steps).toHaveTextContent(fr.home.step1Title);
    expect(steps).toHaveTextContent(fr.home.step2Title);
    expect(steps).toHaveTextContent(fr.home.step3Title);
  });

  it("gives each language its own title and description", () => {
    const tags = meta({ params: { lang: "nl" } } as unknown as Parameters<typeof meta>[0]);

    expect(tags).toContainEqual({ title: "Rijbewijstheorie België – Theorie-examen categorie B" });
    expect(tags).toContainEqual(expect.objectContaining({ name: "description" }));
  });
});

describe("isLanguage", () => {
  it.each(["en", "fr", "nl"])("accepts %s", (lang) => {
    expect(isLanguage(lang)).toBe(true);
  });

  it.each(["de", "EN", "", undefined])("rejects %s", (lang) => {
    expect(isLanguage(lang)).toBe(false);
  });
});
