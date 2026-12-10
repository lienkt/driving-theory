import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const routeParams = vi.hoisted(() => ({ lang: "en" }));

vi.mock("react-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router")>();
  return {
    ...actual,
    Links: () => null,
    Meta: () => null,
    Scripts: () => null,
    ScrollRestoration: () => null,
    useParams: () => routeParams,
  };
});

import { Layout } from "~/root";
import en from "~/i18n/locales/en.json";
import fr from "~/i18n/locales/fr.json";
import nl from "~/i18n/locales/nl.json";

describe("global root layout", () => {
  beforeEach(() => {
    routeParams.lang = "en";
  });

  it.each([
    ["en", en.tutor.open],
    ["fr", fr.tutor.open],
    ["nl", nl.tutor.open],
  ])("renders the fixed chat launcher on %s pages", (language, label) => {
    routeParams.lang = language;

    const html = renderToStaticMarkup(
      <Layout>
        <main>Any app page</main>
      </Layout>,
    );
    const document = new DOMParser().parseFromString(html, "text/html");
    const launcher = document.querySelector(`button[aria-label="${label}"]`);

    expect(document.querySelector("main")?.textContent).toContain("Any app page");
    expect(launcher?.parentElement?.classList.contains("fixed")).toBe(true);
    expect(launcher?.parentElement?.classList.contains("z-[100]")).toBe(true);
    expect(launcher?.classList.contains("tutor-chat-launcher-attention")).toBe(true);
  });
});
