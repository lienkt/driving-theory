import type { ShouldRevalidateFunctionArgs } from "react-router";
import { describe, expect, it } from "vitest";

import { revalidateOnLanguageChange } from "~/lib/loaders";
import * as chapter from "~/routes/chapter";
import * as lesson from "~/routes/lesson";
import * as quiz from "~/routes/quiz";
import * as sign from "~/routes/sign";
import * as signCategory from "~/routes/sign-category";
import * as signs from "~/routes/signs";

const args = (from: string, to: string, defaultShouldRevalidate: boolean) =>
  ({
    currentParams: { lang: from, chapter: "title-1" },
    nextParams: { lang: to, chapter: "title-1" },
    defaultShouldRevalidate,
  }) as unknown as ShouldRevalidateFunctionArgs;

describe("switching language reloads the page content", () => {
  it("reloads when the language changes, even if React Router would not", () => {
    expect(revalidateOnLanguageChange(args("en", "fr", false))).toBe(true);
    expect(revalidateOnLanguageChange(args("fr", "fr", false))).toBe(false);
    expect(revalidateOnLanguageChange(args("fr", "fr", true))).toBe(true);
  });

  it.each([
    ["chapter", chapter],
    ["lesson", lesson],
    ["quiz", quiz],
    ["signs", signs],
    ["sign-category", signCategory],
    ["sign", sign],
  ])("routes/%s uses it", (_, route) => {
    expect(route.shouldRevalidate).toBe(revalidateOnLanguageChange);
  });
});
