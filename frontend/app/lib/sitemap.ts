import { DEFAULT_LANGUAGE, LANGUAGES } from "../i18n/languages";
import type { PageEntry } from "./api-types";
import { sitePages } from "./paths";
import { absoluteUrl, alternateUrls } from "./seo";

const escapeXml = (value: string) =>
  value.replace(/[<>&'"]/g, (char) => `&#${String(char.charCodeAt(0))};`);

/** Absolute URLs that belong in the sitemap: every page in every real translation (D4). */
export function sitemapUrls(siteUrl: string, pages: readonly PageEntry[]): string[] {
  return sitePages(pages).flatMap((page) =>
    LANGUAGES.filter((lang) => page.availableLangs.includes(lang)).map((lang) =>
      absoluteUrl(siteUrl, page.pathFor(lang)),
    ),
  );
}

/**
 * sitemap.xml with hreflang alternates (CONTEXT.md §2). English-fallback pages are left
 * out (D4), and so is "/", which only redirects.
 */
export function buildSitemap(siteUrl: string, pages: readonly PageEntry[]): string {
  const entries = sitePages(pages).flatMap((page) => {
    const alternates = alternateUrls(siteUrl, {
      lang: DEFAULT_LANGUAGE,
      availableLangs: page.availableLangs,
      pathFor: page.pathFor,
    });
    const links = alternates
      .map(
        ([hrefLang, href]) =>
          `    <xhtml:link rel="alternate" hreflang="${hrefLang}" href="${escapeXml(href)}"/>`,
      )
      .join("\n");
    return LANGUAGES.filter((lang) => page.availableLangs.includes(lang)).map((lang) =>
      [
        "  <url>",
        `    <loc>${escapeXml(absoluteUrl(siteUrl, page.pathFor(lang)))}</loc>`,
        `    <lastmod>${escapeXml(page.updatedAt)}</lastmod>`,
        links,
        "  </url>",
      ].join("\n"),
    );
  });

  return [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ...entries,
    "</urlset>",
    "",
  ].join("\n");
}

export function buildRobots(siteUrl: string): string {
  return `User-agent: *\nAllow: /\n\nSitemap: ${siteUrl}/sitemap.xml\n`;
}
