import { describe, expect, it } from "vitest";

import { pickLanguage } from "~/lib/browser-language";
import { LAW_SOURCE } from "~/lib/law-source";
import {
  chapterPath,
  homePath,
  lessonPath,
  officialTextPath,
  pagePath,
  prerenderPaths,
  signQuizPath,
  sitePages,
  quizPath,
  signCategoryPath,
  signPath,
  signsPath,
  switchLanguagePath,
} from "~/lib/paths";

import { pages } from "./fixtures";

describe("URL scheme", () => {
  it("builds every kind of page path", () => {
    expect(homePath("fr")).toBe("/fr");
    expect(chapterPath("nl", "speed")).toBe("/nl/speed");
    expect(lessonPath("en", "speed", "limits")).toBe("/en/speed/limits");
    expect(quizPath("fr", "speed")).toBe("/fr/speed/quiz");
    expect(signsPath("nl")).toBe("/nl/signs");
    expect(signCategoryPath("fr", "c")).toBe("/fr/signs/c");
    expect(signPath("en", "m", "m33-p-2")).toBe("/en/signs/m/m33-p-2");
  });

  it("turns sign /pages entries into paths", () => {
    const at = "2026-11-25T10:00:00Z";
    const langs = ["en" as const];
    expect(
      [
        { kind: "signs" as const, availableLangs: langs, updatedAt: at },
        { kind: "sign_category" as const, categorySlug: "c", availableLangs: langs, updatedAt: at },
        {
          kind: "sign" as const,
          categorySlug: "c",
          signSlug: "c43",
          availableLangs: langs,
          updatedAt: at,
        },
      ].map((page) => pagePath("fr", page)),
    ).toEqual(["/fr/signs", "/fr/signs/c", "/fr/signs/c/c43"]);
    expect(() =>
      pagePath("en", { kind: "sign", categorySlug: "c", availableLangs: [], updatedAt: "" }),
    ).toThrow("no signSlug");
  });

  it("turns /pages entries into paths", () => {
    expect(pages.map((page) => pagePath("fr", page))).toEqual([
      "/fr",
      "/fr/speed",
      "/fr/speed/limits",
      "/fr/speed/quiz",
    ]);
  });

  it("rejects a page entry without its slugs", () => {
    expect(() =>
      pagePath("en", { kind: "lesson", chapterSlug: "speed", availableLangs: [], updatedAt: "" }),
    ).toThrow("no lessonSlug");
    expect(() => pagePath("en", { kind: "chapter", availableLangs: [], updatedAt: "" })).toThrow(
      "no chapterSlug",
    );
  });

  it("pre-renders /, the sitemap, robots.txt and every page in every language", () => {
    const paths = prerenderPaths(pages);
    expect(paths.slice(0, 3)).toEqual(["/", "/sitemap.xml", "/robots.txt"]);
    // en, fr, nl and vi, with the official text page.
    expect(paths).toHaveLength(3 + 4 * (pages.length + 1));
    expect(paths).toContain("/nl/speed/limits"); // English-only lesson: still rendered (D4)
    expect(paths).toContain("/vi/speed/limits");
    expect(new Set(paths).size).toBe(paths.length);
  });
});

describe("sign quiz page", () => {
  const signs = {
    kind: "signs" as const,
    availableLangs: ["en" as const, "fr" as const],
    updatedAt: "2026-12-16T10:00:00Z",
  };

  it("lives under /{lang}/signs/quiz", () => {
    expect(signQuizPath("vi")).toBe("/vi/signs/quiz");
  });

  it("follows the signs page: same languages and date, pre-rendered in every language", () => {
    const quiz = sitePages([...pages, signs]).find(
      (page) => page.pathFor("nl").endsWith("/quiz") && page.pathFor("nl").includes("/signs/"),
    );
    expect(quiz?.pathFor("nl")).toBe("/nl/signs/quiz");
    expect(quiz?.availableLangs).toEqual(["en", "fr"]);
    expect(quiz?.updatedAt).toBe(signs.updatedAt);
    expect(prerenderPaths([...pages, signs])).toContain("/vi/signs/quiz");
  });

  it("is left out when there is no signs page", () => {
    expect(prerenderPaths(pages).some((path) => path.endsWith("/signs/quiz"))).toBe(false);
  });
});

describe("official text page", () => {
  it("lives under /{lang}/official-text, in every language, dated by the law check", () => {
    expect(officialTextPath("fr")).toBe("/fr/official-text");
    const page = sitePages(pages).at(-1);
    expect(page?.pathFor("vi")).toBe("/vi/official-text");
    expect(page?.availableLangs).toEqual(["en", "fr", "nl", "vi"]);
    expect(page?.updatedAt).toBe(LAW_SOURCE.checkedOn);
    expect(prerenderPaths(pages)).toContain("/nl/official-text");
  });
});

describe("switchLanguagePath", () => {
  it.each([
    ["/fr/speed/limits", "nl", "/nl/speed/limits"],
    ["/en", "fr", "/fr"],
    ["/en/speed/quiz", "en", "/en/speed/quiz"],
    ["/nl/speed/", "en", "/en/speed"],
    ["/fr/", "nl", "/nl"],
    ["/", "nl", "/nl"],
    ["/de/speed", "fr", "/fr"],
  ] as const)("%s in %s is %s", (pathname, target, expected) => {
    expect(switchLanguagePath(pathname, target)).toBe(expected);
  });
});

describe("pickLanguage", () => {
  it.each([
    [["fr-BE", "en"], "fr"],
    [["de-DE", "nl-BE"], "nl"],
    [["NL"], "nl"],
    [["de", "es"], "en"],
    [[], "en"],
  ] as const)("%j picks %s", (preferred, expected) => {
    expect(pickLanguage(preferred)).toBe(expected);
  });
});
