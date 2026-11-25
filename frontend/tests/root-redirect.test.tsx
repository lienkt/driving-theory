import { render, screen } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { createRoutesStub, MemoryRouter, useParams } from "react-router";
import { afterEach, describe, expect, it } from "vitest";

import RootRedirect from "~/routes/root-redirect";

function setBrowserLanguages(languages: string[]) {
  Object.defineProperty(window.navigator, "languages", { value: languages, configurable: true });
}

function LangPage() {
  return <p>home {useParams().lang}</p>;
}

describe("/ redirect (T4.6)", () => {
  afterEach(() => {
    setBrowserLanguages(["en-US", "en"]);
  });

  it.each([
    [["nl-BE", "en"], "nl"],
    [["fr-BE"], "fr"],
    [["de-DE"], "en"],
  ])("browser %j goes to /%s", async (languages, expected) => {
    setBrowserLanguages(languages);
    const Stub = createRoutesStub([
      { path: "/", Component: RootRedirect },
      { path: "/:lang", Component: LangPage },
    ]);

    render(<Stub initialEntries={["/"]} />);

    expect(await screen.findByText(`home ${expected}`)).toBeInTheDocument();
  });

  it("pre-renders plain links to every language for browsers without JavaScript", () => {
    const html = renderToString(
      <MemoryRouter>
        <RootRedirect />
      </MemoryRouter>,
    );

    expect(html).toContain('href="/en"');
    expect(html).toContain('href="/fr"');
    expect(html).toContain('href="/nl"');
    expect(html).toContain("Nederlands");
    expect(html).toContain("<h1");
  });
});
