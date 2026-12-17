import { describe, expect, it } from "vitest";

import {
  buildRound,
  inCategories,
  inLanguage,
  OPTION_COUNT,
  quizSigns,
  type QuizSign,
  roundLength,
  shuffle,
} from "~/features/signs/quiz";

// Placeholder signs shaped like the API's SignRef; not real sign content.
const sign = (code: string, categorySlug: string, name: string): QuizSign => ({
  code,
  slug: code.toLowerCase(),
  categorySlug,
  name,
  imagePath: `code-test/${code}.svg`,
});
const signs = [
  ...["A1", "A2", "A3", "A4", "A5", "A6"].map((code) => sign(code, "a", `Danger ${code}`)),
  ...["C1", "C2", "C3"].map((code) => sign(code, "c", `Interdiction ${code}`)),
  sign("E1", "e", "Parking E1"),
];

/** A fixed sequence instead of Math.random, so a round is repeatable. */
function seeded(seed = 1) {
  let state = seed;
  return () => {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}

describe("sign quiz", () => {
  it("only asks about signs with a picture and a name", () => {
    expect(
      quizSigns([
        { code: "A1", slug: "a1", categorySlug: "a", name: "Bend", imagePath: "x.svg" },
        { code: "A2", slug: "a2", categorySlug: "a", name: null, imagePath: "y.svg" },
        { code: "S1", slug: "s1", categorySlug: "s", name: "Unnamed", imagePath: null },
      ]).map((s) => s.code),
    ).toEqual(["A1"]);
  });

  it("shuffles without losing or adding anything", () => {
    expect(shuffle([1, 2, 3, 4, 5], seeded()).sort()).toEqual([1, 2, 3, 4, 5]);
  });

  it("builds a round of different signs, each with four different names, one right", () => {
    const round = buildRound(signs, { length: 8, random: seeded(7) });
    expect(round).toHaveLength(8);
    expect(new Set(round.map((q) => q.sign.slug)).size).toBe(8);
    for (const { sign: asked, options } of round) {
      expect(options).toHaveLength(OPTION_COUNT);
      expect(options.filter((o) => o.slug === asked.slug)).toHaveLength(1);
      expect(new Set(options.map((o) => o.name)).size).toBe(OPTION_COUNT);
    }
  });

  it("takes wrong answers from the same category first", () => {
    for (const { sign: asked, options } of buildRound(signs, {
      categorySlugs: ["a"],
      random: seeded(3),
    })) {
      expect(options.every((o) => o.categorySlug === asked.categorySlug)).toBe(true);
    }
  });

  it("fills up from other categories when a category is small", () => {
    const [question] = buildRound(signs, { categorySlugs: ["e"], random: seeded(5) });
    expect(question?.sign.code).toBe("E1");
    expect(question?.options).toHaveLength(OPTION_COUNT);
  });

  it("sizes a round: a chosen length, capped by what is available, or all", () => {
    expect(roundLength(10, 293)).toBe(10);
    expect(roundLength(30, 9)).toBe(9);
    expect(roundLength("all", 38)).toBe(38);
  });

  it("asks about one category only, and no more questions than it has signs", () => {
    const round = buildRound(signs, { categorySlugs: ["c"], random: seeded(2) });
    expect(round.map((q) => q.sign.categorySlug)).toEqual(["c", "c", "c"]);
  });

  it("mixes the signs of several chosen categories, and only those", () => {
    const round = buildRound(signs, { categorySlugs: ["c", "e"], random: seeded(4) });
    expect(round.map((q) => q.sign.code).sort()).toEqual(["C1", "C2", "C3", "E1"]);
  });

  it("puts a round in another language, keeping signs it has no name for", () => {
    const [question] = buildRound(signs, { categorySlugs: ["c"], random: seeded(6) });
    if (!question) throw new Error("no question");
    const english = signs
      .filter((s) => s.code !== "C3")
      .map((s) => ({ ...s, name: `${s.name} EN` }));
    const [translated] = inLanguage([question], english);
    for (const option of translated?.options ?? []) {
      // C3 has no name in the new language: it keeps the old one.
      const old = signs.find((s) => s.slug === option.slug)?.name ?? "";
      expect(option.name).toBe(option.code === "C3" ? old : `${old} EN`);
    }
    expect(translated?.sign.slug).toBe(question.sign.slug);
  });

  it("uses every category when none is chosen", () => {
    expect(inCategories(signs, [])).toHaveLength(signs.length);
    expect(inCategories(signs, ["a", "e"])).toHaveLength(7);
  });
});
