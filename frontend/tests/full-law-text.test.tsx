import { render, screen } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { describe, expect, it } from "vitest";

import { FullLawText } from "~/components/FullLawText";
import { getI18n } from "~/i18n";
import type { Language } from "~/i18n/languages";

function frame() {
  return screen.getByTitle(/./, { exact: false }).getAttribute("src");
}

function view(lang: Language) {
  return (
    <I18nextProvider i18n={getI18n(lang)}>
      <FullLawText appLanguage={lang} />
    </I18nextProvider>
  );
}

describe("full official 1975 text", () => {
  it("follows the page language: Dutch for nl, French for fr and en", () => {
    const { rerender } = render(view("nl"));
    expect(frame()).toBe("/law/code-1975/official-nl.html");

    rerender(view("fr"));
    expect(frame()).toBe("/law/code-1975/official-fr.html");

    rerender(view("nl"));
    expect(frame()).toBe("/law/code-1975/official-nl.html");

    rerender(view("en"));
    expect(frame()).toBe("/law/code-1975/official-fr.html");
  });
});
