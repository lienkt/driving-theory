import { render, screen } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import fr from "~/i18n/locales/fr.json";
import LangHome, { meta } from "~/routes/lang-home";

describe("placeholder home page", () => {
  it("renders the page in the language of the URL", async () => {
    const Stub = createRoutesStub([
      { path: "/:lang", Component: LangHome, loader: () => ({ lang: "fr", apiStatus: "ok" }) },
    ]);

    render(
      <I18nextProvider i18n={getI18n("fr")}>
        <Stub initialEntries={["/fr"]} />
      </I18nextProvider>,
    );

    expect(await screen.findByRole("heading", { name: fr.app.name })).toBeInTheDocument();
    expect(screen.getByText(fr.home.placeholder)).toBeInTheDocument();
  });

  it("gives each language its own title and description", () => {
    const tags = meta({ loaderData: { lang: "nl", apiStatus: "ok" } } as Parameters<
      typeof meta
    >[0]);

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
