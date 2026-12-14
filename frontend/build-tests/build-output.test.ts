/**
 * T7.3: every pre-rendered page holds its real content and correct SEO tags.
 * Run after `pnpm build`, with the same API and SITE_URL: `make check-build`.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { LANGUAGES, type Language } from "~/i18n/languages";
import en from "~/i18n/locales/en.json";
import fr from "~/i18n/locales/fr.json";
import nl from "~/i18n/locales/nl.json";
import vi from "~/i18n/locales/vi.json";
import { createApiClient } from "~/lib/api";
import type { ChapterSummary, PageEntry, SignCategoryDetail } from "~/lib/api-types";
import { numberedLessonTitle } from "~/lib/lesson-number";
import { pagePath, SIGN_IMAGES_DIR, signImageUrl } from "~/lib/paths";
import { alternateUrls, canonicalUrl, isFallback } from "~/lib/seo";
import { DEFAULT_SITE_URL } from "~/lib/site-url";
import { sitemapUrls } from "~/lib/sitemap";

// `pnpm check-build` runs from frontend/.
const BUILD = join(process.cwd(), "build/client");
const API_URL = process.env.API_URL ?? "http://localhost:8000";
const SITE = (process.env.SITE_URL ?? DEFAULT_SITE_URL).replace(/\/+$/, "");
const UI = { en, fr, nl, vi };

const api = createApiClient(API_URL);
const pagesResult = await api.GET("/api/v1/pages");
if (pagesResult.data === undefined) throw new Error(`GET ${API_URL}/api/v1/pages failed`);
const pages = pagesResult.data.pages;

const sidebars = new Map<Language, ChapterSummary[]>();
// Sign categories by language and slug: their names and their signs' names.
const signCategories = new Map<string, SignCategoryDetail>();
for (const lang of LANGUAGES) {
  const result = await api.GET("/api/v1/chapters", { params: { query: { lang } } });
  if (result.data === undefined) throw new Error(`GET /api/v1/chapters?lang=${lang} failed`);
  sidebars.set(lang, result.data.chapters);
  for (const page of pages.filter((p) => p.kind === "sign_category")) {
    const category = page.categorySlug ?? "";
    const detail = await api.GET("/api/v1/signs/{category}", {
      params: { path: { category }, query: { lang } },
    });
    if (detail.data === undefined) throw new Error(`GET /api/v1/signs/${category} failed`);
    signCategories.set(`${lang}:${category}`, detail.data);
  }
}

/** The <h1> each page must show, from the API (or the UI strings for home). */
function expectedHeading(lang: Language, page: PageEntry): string | null {
  const chapter = sidebars.get(lang)?.find((c) => c.slug === page.chapterSlug);
  switch (page.kind) {
    case "home":
      return UI[lang].home.heading;
    case "chapter":
      return chapter?.title ?? null;
    case "lesson": {
      // A "Title II · Articles 9–11 — Topic" lesson shows the topic as its heading.
      const title = chapter?.lessons.find((l) => l.slug === page.lessonSlug)?.title;
      return title === undefined ? null : (numberedLessonTitle(title)?.title ?? title);
    }
    case "quiz":
      return null; // Phase 6 decides the quiz heading; only "not empty" is checked.
    case "signs":
      return UI[lang].nav.signs;
    case "sign_category":
      return signCategories.get(`${lang}:${page.categorySlug ?? ""}`)?.name ?? null;
    case "sign": {
      const category = signCategories.get(`${lang}:${page.categorySlug ?? ""}`);
      const sign = category?.signs.find((s) => s.slug === page.signSlug);
      if (!sign) return null;
      return sign.name ?? UI[lang].signs.signTitle.replace("{{code}}", sign.code);
    }
  }
}

function readPage(path: string): Document {
  const file = join(BUILD, path, "index.html");
  expect(existsSync(file), `${file} exists`).toBe(true);
  return new DOMParser().parseFromString(readFileSync(file, "utf8"), "text/html");
}

/**
 * Empty a parsed page once checked. jsdom keeps parsed documents alive long after the test,
 * and with 1,000+ pages (a sign page holds its category page too) the run ran out of memory.
 */
function release(doc: Document): void {
  doc.documentElement.replaceChildren();
}

const cases = pages.flatMap((page) =>
  LANGUAGES.map((lang) => ({ path: pagePath(lang, page), lang, page })),
);

describe("pre-rendered pages", () => {
  it("covers every page from /api/v1/pages", () => {
    expect(cases.length).toBeGreaterThan(0);
  });

  it.each(cases)("$path", ({ path, lang, page }) => {
    const doc = readPage(path);
    const seo = {
      lang,
      availableLangs: page.availableLangs,
      pathFor: (l: Language) => pagePath(l, page),
    };

    expect(doc.documentElement.lang).toBe(lang);
    expect(doc.title.trim()).not.toBe("");
    expect(
      doc.querySelector('meta[name="description"]')?.getAttribute("content")?.trim(),
    ).toBeTruthy();

    const heading = doc.querySelector("h1")?.textContent.trim() ?? "";
    const expected = expectedHeading(lang, page);
    if (expected === null) expect(heading).not.toBe("");
    else expect(heading).toBe(expected);

    expect(doc.querySelector('link[rel="canonical"]')?.getAttribute("href")).toBe(
      canonicalUrl(SITE, seo),
    );
    const alternates = [...doc.querySelectorAll('link[rel="alternate"][hreflang]')].map((link) => [
      link.getAttribute("hreflang"),
      link.getAttribute("href"),
    ]);
    expect(alternates).toEqual(alternateUrls(SITE, seo));

    // An English-fallback page says so (D4).
    expect(doc.querySelector('[role="note"]') !== null).toBe(isFallback(seo));
    release(doc);
  });

  it("/ links to every language and is not indexed", () => {
    const doc = readPage("/");
    const links = [...doc.querySelectorAll("main a[href]")].map((a) => a.getAttribute("href"));
    expect(links).toEqual(LANGUAGES.map((lang) => `/${lang}`));
    expect(doc.querySelector('meta[name="robots"]')?.getAttribute("content")).toBe(
      "noindex, follow",
    );
  });

  it("has the SPA fallback for paths that aren't pre-rendered (ADR-003)", () => {
    expect(existsSync(join(BUILD, "__spa-fallback.html"))).toBe(true);
  });
});

const imagesResult = await api.GET("/api/v1/sign-images");
if (imagesResult.data === undefined) throw new Error("GET /api/v1/sign-images failed");
const images = imagesResult.data.images;

describe("sign images (Phase 8e)", () => {
  it.each(images.map((image) => ({ ...image, url: signImageUrl(image.path) })))(
    "$url is copied unchanged",
    ({ path, sha256 }) => {
      const file = join(BUILD, SIGN_IMAGES_DIR, path);
      expect(existsSync(file), `${file} exists`).toBe(true);
      expect(createHash("sha256").update(readFileSync(file)).digest("hex")).toBe(sha256);
    },
  );

  it("every image a page shows is in the build", () => {
    const shown = new Set<string>();
    for (const { path } of cases.filter((c) => c.page.kind.startsWith("sign"))) {
      const doc = readPage(path);
      for (const img of doc.querySelectorAll(`img[src^="/${SIGN_IMAGES_DIR}/"]`)) {
        shown.add(img.getAttribute("src") ?? "");
      }
      release(doc);
    }
    const copied = new Set(images.map((image) => signImageUrl(image.path)));
    expect([...shown].filter((src) => !copied.has(src))).toEqual([]);
  }, 60_000); // reads every sign page (about 1,000)
});

describe("sitemap.xml and robots.txt", () => {
  it("lists exactly the real translations, each with lastmod and hreflang", () => {
    const xml = readFileSync(join(BUILD, "sitemap.xml"), "utf8");
    const doc = new DOMParser().parseFromString(xml, "application/xml");
    const urls = [...doc.getElementsByTagName("url")];

    const locs = urls.map((url) => url.getElementsByTagName("loc")[0]?.textContent);
    expect(locs).toEqual(sitemapUrls(SITE, pages));
    for (const url of urls) {
      expect(url.getElementsByTagName("lastmod")[0]?.textContent).toBeTruthy();
      const hreflangs = [...url.getElementsByTagName("xhtml:link")].map((l) =>
        l.getAttribute("hreflang"),
      );
      expect(hreflangs).toContain("x-default");
    }
  });

  it("robots.txt points to the sitemap", () => {
    expect(readFileSync(join(BUILD, "robots.txt"), "utf8")).toContain(
      `Sitemap: ${SITE}/sitemap.xml`,
    );
  });
});
