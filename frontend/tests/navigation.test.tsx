import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import { AppShell } from "~/features/navigation/AppShell";
import { getI18n } from "~/i18n";
import type { Language } from "~/i18n/languages";
import fr from "~/i18n/locales/fr.json";

import { chapters } from "./fixtures";

function renderShell(path: string, lang: Language = "en") {
  const Stub = createRoutesStub([
    {
      path: "/:lang/:chapter?/:lesson?",
      Component: () => (
        <AppShell lang={lang} chapters={chapters}>
          <p>page content</p>
        </AppShell>
      ),
    },
  ]);
  render(
    <I18nextProvider i18n={getI18n(lang)}>
      <Stub initialEntries={[path]} />
    </I18nextProvider>,
  );
}

const sidebar = () => screen.getByRole("navigation", { name: "Chapters" });
const chapterGroup = (title: string) => {
  const details = within(sidebar()).getByText(title).closest("details");
  if (!details) throw new Error(`no <details> for ${title}`);
  return details;
};

describe("sidebar (T4.3)", () => {
  it("lists the chapters in order with their lessons and quiz", async () => {
    renderShell("/en/speed/limits");
    await screen.findByText("page content");

    const titles = within(sidebar())
      .getAllByRole("listitem")
      .map((item) => item.querySelector("summary")?.textContent)
      .filter(Boolean);
    expect(titles).toEqual(["Public roads", "Speed"]);

    const speed = within(chapterGroup("Speed"));
    expect(speed.getByRole("link", { name: "Overview" })).toHaveAttribute("href", "/en/speed");
    expect(speed.getByRole("link", { name: "Limits" })).toHaveAttribute("href", "/en/speed/limits");
    expect(speed.getByRole("link", { name: "Zones" })).toHaveAttribute("href", "/en/speed/zones");
    const links = speed.getAllByRole("link").map((link) => link.textContent);
    expect(links.at(-1)).toBe("Questions");
    expect(speed.getByRole("link", { name: "Questions" })).toHaveAttribute(
      "href",
      "/en/speed/quiz",
    );
  });

  it("hides Questions when a chapter has no questions", async () => {
    renderShell("/en/speed");
    await screen.findByText("page content");
    expect(
      within(chapterGroup("Public roads")).queryByRole("link", { name: "Questions" }),
    ).not.toBeInTheDocument();
  });

  it("opens the current chapter and marks the current page", async () => {
    renderShell("/en/speed/limits");
    await screen.findByText("page content");

    expect(chapterGroup("Speed")).toHaveAttribute("open");
    expect(chapterGroup("Public roads")).not.toHaveAttribute("open");
    expect(within(sidebar()).getByRole("link", { name: "Limits" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(
      within(chapterGroup("Speed")).getByRole("link", { name: "Overview" }),
    ).not.toHaveAttribute("aria-current");
  });

  it("has a skip link to the main content", async () => {
    renderShell("/en");
    expect(await screen.findByRole("link", { name: "Skip to content" })).toHaveAttribute(
      "href",
      "#main",
    );
    expect(screen.getByRole("main")).toHaveAttribute("id", "main");
  });

  it("leaves the sidebar out on the home page, which lists the chapters itself", async () => {
    renderShell("/en");
    await screen.findByText("page content");
    expect(screen.queryByRole("navigation", { name: "Chapters" })).not.toBeInTheDocument();
    // The mobile menu still opens the chapter list.
    expect(screen.getByRole("button", { name: "Open menu" })).toBeInTheDocument();
  });

  it("shows the sidebar on sign pages, with a link to the sign catalogue", async () => {
    renderShell("/en/signs");
    await screen.findByText("page content");
    expect(within(sidebar()).getByRole("link", { name: "Road signs" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("shows the source of the lessons in the footer", async () => {
    renderShell("/fr/speed", "fr");
    expect(await screen.findByRole("contentinfo")).toHaveTextContent(fr.footer.source);
  });
});

it("marks the current page even with a trailing slash (pre-rendered URL)", async () => {
  renderShell("/en/speed/");
  await screen.findByText("page content");
  expect(within(chapterGroup("Speed")).getByRole("link", { name: "Overview" })).toHaveAttribute(
    "aria-current",
    "page",
  );
  const switcher = screen.getByRole("navigation", { name: "Language" });
  expect(within(switcher).getByRole("link", { name: "Nederlands" })).toHaveAttribute(
    "href",
    "/nl/speed",
  );
});

describe("mobile drawer (T4.4)", () => {
  it("opens with the menu button and closes when a link is followed", async () => {
    const user = userEvent.setup();
    renderShell("/en/speed");
    const button = await screen.findByRole("button", { name: "Open menu" });
    expect(button).toHaveAttribute("aria-expanded", "false");

    await user.click(button);

    const drawer = document.getElementById("navigation-drawer");
    expect(drawer).toHaveAttribute("open");
    expect(button).toHaveAttribute("aria-expanded", "true");
    if (!drawer) throw new Error("no drawer");
    await user.click(within(drawer).getByRole("link", { name: "Zones" }));

    expect(drawer).not.toHaveAttribute("open");
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  it("closes with its close button", async () => {
    const user = userEvent.setup();
    renderShell("/en/speed");
    await user.click(await screen.findByRole("button", { name: "Open menu" }));

    await user.click(screen.getByRole("button", { name: "Close menu" }));

    expect(document.getElementById("navigation-drawer")).not.toHaveAttribute("open");
  });

  it("stays in sync when the browser closes it (Esc)", async () => {
    const user = userEvent.setup();
    renderShell("/en/speed");
    const button = await screen.findByRole("button", { name: "Open menu" });
    await user.click(button);

    (document.getElementById("navigation-drawer") as HTMLDialogElement).close();

    expect(await screen.findByRole("button", { name: "Open menu", expanded: false })).toBe(button);
    expect(screen.queryByRole("button", { name: "Close menu" })).not.toBeInTheDocument();
  });
});

describe("language switcher (T4.5)", () => {
  it("links to the same page in every language", async () => {
    renderShell("/fr/speed/limits", "fr");
    const switcher = await screen.findByRole("navigation", { name: fr.nav.language });

    const links = within(switcher).getAllByRole("link");
    expect(links.map((link) => [link.textContent, link.getAttribute("href")])).toEqual([
      ["en", "/en/speed/limits"],
      ["fr", "/fr/speed/limits"],
      ["nl", "/nl/speed/limits"],
      ["vi", "/vi/speed/limits"],
    ]);
    expect(within(switcher).getByRole("link", { name: "Français" })).toHaveAttribute(
      "aria-current",
      "true",
    );
    expect(within(switcher).getByRole("link", { name: "Nederlands" })).toHaveAttribute(
      "hreflang",
      "nl",
    );
  });

  it("switches language without a full page load", async () => {
    const user = userEvent.setup();
    renderShell("/fr/speed/limits", "fr");
    const switcher = await screen.findByRole("navigation", { name: fr.nav.language });

    await user.click(within(switcher).getByRole("link", { name: "Nederlands" }));

    // Still the same rendered app (client-side navigation), now on the nl URL.
    expect(await screen.findByText("page content")).toBeInTheDocument();
  });
});

describe("contents tied to the lesson (sidebar)", () => {
  function renderLesson() {
    const Stub = createRoutesStub([
      {
        path: "/:lang/:chapter/:lesson",
        id: "routes/lesson",
        loader: () => ({
          lang: "en",
          lesson: { bodyMd: "## Adapt\n\nText.\n\n### Rain\n\nMore.\n\n## Stop\n\nEnd." },
        }),
        Component: () => (
          <AppShell lang="en" chapters={chapters}>
            <p>page content</p>
          </AppShell>
        ),
      },
    ]);
    render(
      <I18nextProvider i18n={getI18n("en")}>
        <Stub initialEntries={["/en/speed/limits"]} />
      </I18nextProvider>,
    );
  }

  it("lists the lesson's sections under it, linked to their headings", async () => {
    renderLesson();
    await screen.findByText("page content");
    const sections = await within(sidebar()).findByRole("list", {
      name: "Sections of this lesson",
    });
    expect(
      within(sections)
        .getAllByRole("link")
        .map((link) => [link.textContent, link.getAttribute("href")]),
    ).toEqual([
      ["Adapt", "#adapt"],
      ["Rain", "#rain"],
      ["Stop", "#stop"],
    ]);
    expect(
      within(sidebar()).getByRole("progressbar", { name: "Reading progress" }),
    ).toBeInTheDocument();
  });

  it("opens and closes every chapter at once", async () => {
    const user = userEvent.setup();
    renderLesson();
    await screen.findByText("page content");

    await user.click(within(sidebar()).getByRole("button", { name: "Expand all" }));
    expect(chapterGroup("Public roads")).toHaveAttribute("open");
    expect(chapterGroup("Speed")).toHaveAttribute("open");

    await user.click(within(sidebar()).getByRole("button", { name: "Collapse all" }));
    expect(chapterGroup("Public roads")).not.toHaveAttribute("open");
    expect(chapterGroup("Speed")).not.toHaveAttribute("open");
  });
});
