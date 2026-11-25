import { describe, expect, it } from "vitest";

import { pickLanguage } from "~/lib/browser-language";
import {
  chapterPath,
  homePath,
  lessonPath,
  pagePath,
  prerenderPaths,
  quizPath,
  switchLanguagePath,
} from "~/lib/paths";

import { pages } from "./fixtures";

describe("URL scheme", () => {
  it("builds every kind of page path", () => {
    expect(homePath("fr")).toBe("/fr");
    expect(chapterPath("nl", "speed")).toBe("/nl/speed");
    expect(lessonPath("en", "speed", "limits")).toBe("/en/speed/limits");
    expect(quizPath("fr", "speed")).toBe("/fr/speed/quiz");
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
    expect(paths).toHaveLength(3 + 3 * pages.length);
    expect(paths).toContain("/nl/speed/limits"); // English-only lesson: still rendered (D4)
    expect(new Set(paths).size).toBe(paths.length);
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
