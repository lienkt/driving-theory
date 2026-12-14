import { describe, expect, it } from "vitest";

import en from "~/i18n/locales/en.json";
import fr from "~/i18n/locales/fr.json";
import nl from "~/i18n/locales/nl.json";
import vi from "~/i18n/locales/vi.json";

function keysOf(value: unknown, prefix = ""): string[] {
  if (typeof value !== "object" || value === null) return [prefix];
  return Object.entries(value).flatMap(([key, child]) =>
    keysOf(child, prefix ? `${prefix}.${key}` : key),
  );
}

describe("UI translations", () => {
  const english = keysOf(en).sort();

  it.each([
    ["fr", fr],
    ["nl", nl],
    ["vi", vi],
  ])("%s has exactly the same keys as en", (_lang, locale) => {
    expect(keysOf(locale).sort()).toEqual(english);
  });

  it.each([
    ["en", en],
    ["fr", fr],
    ["nl", nl],
    ["vi", vi],
  ])("%s has no empty strings", (_lang, locale) => {
    const flat = JSON.stringify(locale);
    expect(flat).not.toContain('""');
  });
});
