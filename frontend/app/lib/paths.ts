// Relative import: react-router.config.ts loads this file, and the "~" alias only
// exists inside Vite.
import { LANGUAGES, type Language } from "../i18n/languages";
import type { PageEntry } from "./api-types";
import { LAW_SOURCE } from "./law-source";

/**
 * The URL scheme (ADR-001). It is permanent once published, so every link and the
 * pre-render list are built here and nowhere else.
 */
export const QUIZ_SEGMENT = "quiz";

export const homePath = (lang: Language) => `/${lang}`;
export const chapterPath = (lang: Language, chapter: string) => `/${lang}/${chapter}`;
export const lessonPath = (lang: Language, chapter: string, lesson: string) =>
  `/${lang}/${chapter}/${lesson}`;
export const quizPath = (lang: Language, chapter: string) => `/${lang}/${chapter}/${QUIZ_SEGMENT}`;

// Road signs (Phase 8d). "signs" can't be a chapter slug: content/signs/ is the catalogue.
export const SIGNS_SEGMENT = "signs";
export const signsPath = (lang: Language) => `/${lang}/${SIGNS_SEGMENT}`;
export const signCategoryPath = (lang: Language, category: string) =>
  `/${lang}/${SIGNS_SEGMENT}/${category}`;
export const signPath = (lang: Language, category: string, sign: string) =>
  `/${lang}/${SIGNS_SEGMENT}/${category}/${sign}`;

/** The sign quiz. "quiz" can't be a sign category: categories are named after their codes. */
export const SIGN_QUIZ_SEGMENT = "quiz";
export const signQuizPath = (lang: Language) => `/${lang}/${SIGNS_SEGMENT}/${SIGN_QUIZ_SEGMENT}`;

/** The full official text of the 1975 code. Never a chapter slug: chapters are "title-…". */
export const OFFICIAL_TEXT_SEGMENT = "official-text";
export const officialTextPath = (lang: Language) => `/${lang}/${OFFICIAL_TEXT_SEGMENT}`;

/** Sign images, copied from the API at build time (Phase 8e); proxied to the API in dev. */
export const SIGN_IMAGES_DIR = "sign-images";
export const signImageUrl = (path: string) => `/${SIGN_IMAGES_DIR}/${path}`;

/** The URL of one page from GET /api/v1/pages, in one language. */
export function pagePath(lang: Language, page: PageEntry): string {
  switch (page.kind) {
    case "home":
      return homePath(lang);
    case "signs":
      return signsPath(lang);
    case "sign_category":
      return signCategoryPath(lang, requireSlug(page, "categorySlug"));
    case "sign":
      return signPath(lang, requireSlug(page, "categorySlug"), requireSlug(page, "signSlug"));
  }
  const chapter = requireSlug(page, "chapterSlug");
  switch (page.kind) {
    case "chapter":
      return chapterPath(lang, chapter);
    case "quiz":
      return quizPath(lang, chapter);
    case "lesson":
      return lessonPath(lang, chapter, requireSlug(page, "lessonSlug"));
  }
}

function requireSlug(
  page: PageEntry,
  field: "chapterSlug" | "lessonSlug" | "categorySlug" | "signSlug",
): string {
  const slug = page[field];
  if (!slug) throw new Error(`page of kind "${page.kind}" has no ${field}`);
  return slug;
}

/** A page of the site: from GET /api/v1/pages, or derived from one of them. */
export interface SitePage {
  pathFor: (lang: Language) => string;
  availableLangs: readonly Language[];
  updatedAt: string;
}

/**
 * Every page of the site. The API lists the content pages; the sign quiz is built from the
 * sign catalogue, so it follows the signs page (same languages, same date). The official
 * text page exists in every language and changes when the law copy is checked again.
 */
export function sitePages(pages: readonly PageEntry[]): SitePage[] {
  const all: SitePage[] = pages.map((page) => ({
    pathFor: (lang) => pagePath(lang, page),
    availableLangs: page.availableLangs,
    updatedAt: page.updatedAt,
  }));
  const signs = pages.find((page) => page.kind === "signs");
  if (signs) {
    all.push({
      pathFor: signQuizPath,
      availableLangs: signs.availableLangs,
      updatedAt: signs.updatedAt,
    });
  }
  all.push({
    pathFor: officialTextPath,
    availableLangs: LANGUAGES,
    updatedAt: LAW_SOURCE.checkedOn,
  });
  return all;
}

export const SITEMAP_PATH = "/sitemap.xml";
export const ROBOTS_PATH = "/robots.txt";

/**
 * Every pre-rendered path: "/", the sitemap and robots.txt, plus each page in each
 * language. Untranslated pages are rendered too; they show English with a notice (D4).
 */
export function prerenderPaths(pages: readonly PageEntry[]): string[] {
  return [
    "/",
    SITEMAP_PATH,
    ROBOTS_PATH,
    ...LANGUAGES.flatMap((lang) => sitePages(pages).map((page) => page.pathFor(lang))),
  ];
}

/**
 * "/fr/speed/" and "/fr/speed" are the same page: pre-rendering and many static hosts
 * add the trailing slash. Compare and build links without it.
 */
export function normalizePath(pathname: string): string {
  const trimmed = pathname.replace(/\/+$/, "");
  return trimmed === "" ? "/" : trimmed;
}

/** The same page in another language: only the /{lang}/ prefix changes. */
export function switchLanguagePath(pathname: string, target: Language): string {
  const [, first, ...rest] = normalizePath(pathname).split("/");
  if (first === undefined || !(LANGUAGES as readonly string[]).includes(first)) {
    return homePath(target);
  }
  return ["", target, ...rest].join("/");
}
