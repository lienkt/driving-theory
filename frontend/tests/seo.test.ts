import { describe, expect, it } from "vitest";

import type { Language } from "~/i18n/languages";
import { chapterPath } from "~/lib/paths";
import { alternateUrls, canonicalUrl, isFallback, seoLinks } from "~/lib/seo";
import { buildRobots, buildSitemap, sitemapUrls } from "~/lib/sitemap";

import { pages } from "./fixtures";

const SITE = "https://example.test";
const speed = (lang: Language, availableLangs: Language[]) => ({
  lang,
  availableLangs,
  pathFor: (l: Language) => chapterPath(l, "speed"),
});

describe("canonical and hreflang (T5.3)", () => {
  it("points a translated page at itself", () => {
    expect(isFallback(speed("fr", ["en", "fr"]))).toBe(false);
    expect(canonicalUrl(SITE, speed("fr", ["en", "fr"]))).toBe("https://example.test/fr/speed/");
  });

  it("points an English-fallback page at the English page (D4)", () => {
    expect(isFallback(speed("nl", ["en", "fr"]))).toBe(true);
    expect(canonicalUrl(SITE, speed("nl", ["en", "fr"]))).toBe("https://example.test/en/speed/");
  });

  it("lists only real translations plus x-default, the same on every version", () => {
    const expected = [
      ["en", "https://example.test/en/speed/"],
      ["fr", "https://example.test/fr/speed/"],
      ["x-default", "https://example.test/en/speed/"],
    ];
    for (const lang of ["en", "fr", "nl"] as const) {
      expect(alternateUrls(SITE, speed(lang, ["fr", "en"]))).toEqual(expected);
    }
  });

  it("turns them into <link> meta descriptors", () => {
    expect(seoLinks(SITE, speed("en", ["en"]))).toEqual([
      { tagName: "link", rel: "canonical", href: "https://example.test/en/speed/" },
      { tagName: "link", rel: "alternate", hrefLang: "en", href: "https://example.test/en/speed/" },
      {
        tagName: "link",
        rel: "alternate",
        hrefLang: "x-default",
        href: "https://example.test/en/speed/",
      },
    ]);
  });
});

describe("sitemap.xml (T7.1)", () => {
  it("lists every page in its real translations only", () => {
    expect(sitemapUrls(SITE, pages)).toEqual([
      "https://example.test/en/",
      "https://example.test/fr/",
      "https://example.test/nl/",
      "https://example.test/en/speed/",
      "https://example.test/fr/speed/",
      "https://example.test/nl/speed/",
      "https://example.test/en/speed/limits/", // English only: no /fr or /nl (D4)
      "https://example.test/en/speed/quiz/",
      // The official text page: every language.
      "https://example.test/en/official-text/",
      "https://example.test/fr/official-text/",
      "https://example.test/nl/official-text/",
      "https://example.test/vi/official-text/",
    ]);
  });

  it("writes valid sitemap XML with lastmod and hreflang alternates", () => {
    const xml = buildSitemap(SITE, pages);
    const doc = new DOMParser().parseFromString(xml, "application/xml");

    expect(doc.querySelector("parsererror")).toBeNull();
    const urls = [...doc.getElementsByTagName("url")];
    expect(urls).toHaveLength(12);
    const limits = urls.find(
      (url) =>
        url.getElementsByTagName("loc")[0]?.textContent === "https://example.test/en/speed/limits/",
    );
    expect(limits?.getElementsByTagName("lastmod")[0]?.textContent).toBe("2026-11-25T10:00:00Z");
    const links = [...(limits?.getElementsByTagName("xhtml:link") ?? [])].map((link) => [
      link.getAttribute("hreflang"),
      link.getAttribute("href"),
    ]);
    expect(links).toEqual([
      ["en", "https://example.test/en/speed/limits/"],
      ["x-default", "https://example.test/en/speed/limits/"],
    ]);
    expect(xml).not.toContain("https://example.test/</loc>"); // "/" only redirects
  });
});

describe("robots.txt (T7.2)", () => {
  it("allows everything and points to the sitemap", () => {
    expect(buildRobots(SITE)).toBe(
      "User-agent: *\nAllow: /\n\nSitemap: https://example.test/sitemap.xml\n",
    );
  });
});
