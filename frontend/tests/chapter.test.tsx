import { render, screen } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { getI18n } from "~/i18n";
import fr from "~/i18n/locales/fr.json";
import type { ChapterDetail } from "~/lib/api-types";
import ChapterPage, { loader, meta } from "~/routes/chapter";

import { speed } from "./fixtures";

const api = vi.hoisted(() => ({ GET: vi.fn() }));
vi.mock("~/lib/api", () => ({ createApiClient: () => api }));

type LoaderArgs = Parameters<typeof loader>[0];
const loaderArgs = (params: Record<string, string>) => ({ params }) as unknown as LoaderArgs;

function renderChapter(chapter: ChapterDetail) {
  const Stub = createRoutesStub([
    { path: "/:lang/:chapter", Component: ChapterPage, loader: () => ({ lang: "fr", chapter }) },
  ]);
  render(
    <I18nextProvider i18n={getI18n("fr")}>
      <Stub initialEntries={[`/fr/${chapter.slug}`]} />
    </I18nextProvider>,
  );
}

describe("chapter overview (T4.7)", () => {
  beforeEach(() => {
    api.GET.mockReset();
  });

  it("shows the lessons, the quiz link and the English-fallback notice", async () => {
    renderChapter(speed); // contentLang "en" on a French page

    expect(await screen.findByRole("heading", { level: 1, name: "Speed" })).toBeInTheDocument();
    expect(
      screen.getByText(fr.chapter.number.replace("{{number}}", String(speed.position))),
    ).toBeInTheDocument();
    expect(screen.getByRole("note")).toHaveTextContent(fr.fallback.notice);
    expect(screen.getByRole("link", { name: "Limits" })).toHaveAttribute(
      "href",
      "/fr/speed/limits",
    );
    expect(
      screen.getByRole("link", { name: "S'entraîner avec les questions du chapitre (3)" }),
    ).toHaveAttribute("href", "/fr/speed/quiz");
  });

  it("says when a chapter has no lessons or questions yet", async () => {
    renderChapter({ ...speed, contentLang: "fr", lessons: [], questionCount: 0 });

    expect(await screen.findByText(fr.chapter.noLessons)).toBeInTheDocument();
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /questions/ })).not.toBeInTheDocument();
  });

  it("loads the chapter in the URL's language", async () => {
    api.GET.mockResolvedValue({ data: speed, response: new Response(null, { status: 200 }) });

    await expect(loader(loaderArgs({ lang: "nl", chapter: "speed" }))).resolves.toEqual({
      lang: "nl",
      chapter: speed,
    });
    expect(api.GET).toHaveBeenCalledWith("/api/v1/chapters/{chapter}", {
      params: { path: { chapter: "speed" }, query: { lang: "nl" } },
    });
  });

  it("turns an unknown chapter or language into a 404 page", async () => {
    api.GET.mockResolvedValue({ data: undefined, response: new Response(null, { status: 404 }) });

    await expect(loader(loaderArgs({ lang: "fr", chapter: "nope" }))).rejects.toMatchObject({
      init: { status: 404 },
    });
    await expect(loader(loaderArgs({ lang: "de", chapter: "speed" }))).rejects.toMatchObject({
      init: { status: 404 },
    });
  });

  it("stops the build when the API fails", async () => {
    api.GET.mockResolvedValue({ data: undefined, response: new Response(null, { status: 500 }) });

    await expect(loader(loaderArgs({ lang: "fr", chapter: "speed" }))).rejects.toThrow(
      "GET /api/v1/chapters/speed failed with status 500",
    );
  });

  it("titles the page with the chapter and the site name", () => {
    const tags = meta({ loaderData: { lang: "fr", chapter: speed } } as unknown as Parameters<
      typeof meta
    >[0]);
    expect(tags).toContainEqual({ title: "Speed – Théorie du permis Belgique" });
    expect(tags).toContainEqual({ name: "description", content: "About speed" });
  });
});
