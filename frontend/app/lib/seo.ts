import type { MetaDescriptor } from "react-router";

import { DEFAULT_LANGUAGE, LANGUAGES, type Language } from "../i18n/languages";

/**
 * SEO rules (CONTEXT.md §2):
 * - canonical: the page itself; an English-fallback page points to the English page (D4);
 * - hreflang: one alternate per language with a real translation, plus x-default → en
 *   (open question 5). Every language version of a page lists the same set.
 * All URLs are absolute, built from SITE_URL, and end in "/".
 */
export interface SeoPage {
  lang: Language;
  /** Languages this page is really translated into (from the API). */
  availableLangs: readonly Language[];
  /** The page's path in a given language. */
  pathFor: (lang: Language) => string;
}

/**
 * The public URL of a page. Every page is pre-rendered as {path}/index.html, and static
 * hosts such as Cloudflare Pages serve it at {path}/ and redirect {path} there. Canonical,
 * hreflang and sitemap URLs therefore end in "/", so search engines never meet a redirect.
 * Links inside the site keep the form without the slash (paths.ts).
 */
export const absoluteUrl = (siteUrl: string, path: string) =>
  `${siteUrl}${path.endsWith("/") ? path : `${path}/`}`;

export function isFallback(page: Pick<SeoPage, "lang" | "availableLangs">): boolean {
  return !page.availableLangs.includes(page.lang);
}

export function canonicalUrl(siteUrl: string, page: SeoPage): string {
  const lang = isFallback(page) ? DEFAULT_LANGUAGE : page.lang;
  return absoluteUrl(siteUrl, page.pathFor(lang));
}

/** hreflang → absolute URL, in site order, then x-default. */
export function alternateUrls(siteUrl: string, page: SeoPage): [string, string][] {
  const langs = LANGUAGES.filter((lang) => page.availableLangs.includes(lang));
  return [
    ...langs.map((lang): [string, string] => [lang, absoluteUrl(siteUrl, page.pathFor(lang))]),
    ["x-default", absoluteUrl(siteUrl, page.pathFor(DEFAULT_LANGUAGE))],
  ];
}

/** The <link> tags for a route's meta export. */
export function seoLinks(siteUrl: string, page: SeoPage): MetaDescriptor[] {
  return [
    { tagName: "link", rel: "canonical", href: canonicalUrl(siteUrl, page) },
    ...alternateUrls(siteUrl, page).map(([hrefLang, href]) => ({
      tagName: "link",
      rel: "alternate",
      hrefLang,
      href,
    })),
  ];
}
