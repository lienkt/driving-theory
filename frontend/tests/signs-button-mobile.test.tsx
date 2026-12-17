import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet } from "react-router";
import { afterEach, describe, expect, it } from "vitest";

import { AppShell } from "~/features/navigation/AppShell";
import { getI18n } from "~/i18n";

import { chapters } from "./fixtures";

function Shell() {
  return (
    <I18nextProvider i18n={getI18n("en")}>
      <AppShell lang="en" chapters={chapters}>
        <Outlet />
      </AppShell>
    </I18nextProvider>
  );
}

function renderAt(path: string) {
  const Stub = createRoutesStub([
    {
      path: "/:lang",
      Component: Shell,
      children: [
        { path: "signs", Component: () => <h1>Signs page</h1> },
        { path: ":chapter/:lesson", Component: () => <h1>Lesson page</h1> },
      ],
    },
  ]);
  render(<Stub initialEntries={[path]} />);
}

/** Scrolls the window to `y` on a 5,000 px page and lets the button react. */
async function scrollTo(y: number) {
  Object.defineProperty(window, "scrollY", { value: y, configurable: true });
  fireEvent.scroll(window);
  await new Promise((resolve) => requestAnimationFrame(resolve));
}

afterEach(() => {
  Object.defineProperty(window, "scrollY", { value: 0, configurable: true });
  Reflect.deleteProperty(document.documentElement, "scrollHeight");
});

describe("the road signs button on phones", () => {
  it("floats over every page but the sign pages", async () => {
    renderAt("/en/speed/limits");
    await screen.findByRole("heading", { name: "Lesson page" });
    const floating = screen.getByTestId("floating-signs");
    expect(within(floating).getByRole("link", { name: "Road signs" })).toHaveAttribute(
      "href",
      "/en/signs",
    );
  });

  it("is not on the sign pages", async () => {
    renderAt("/en/signs");
    await screen.findByRole("heading", { name: "Signs page" });
    expect(screen.queryByTestId("floating-signs")).not.toBeInTheDocument();
  });

  it("slides away while scrolling down and comes back on scrolling up", async () => {
    Object.defineProperty(document.documentElement, "scrollHeight", {
      value: 5000,
      configurable: true,
    });
    renderAt("/en/speed/limits");
    await screen.findByRole("heading", { name: "Lesson page" });
    const floating = screen.getByTestId("floating-signs");
    expect(floating).toHaveAttribute("data-state", "shown");

    await scrollTo(400);
    await waitFor(() => {
      expect(floating).toHaveAttribute("data-state", "hidden");
    });
    await scrollTo(300);
    await waitFor(() => {
      expect(floating).toHaveAttribute("data-state", "shown");
    });
    // At the end of the page it stays.
    await scrollTo(1000);
    await scrollTo(5000 - window.innerHeight);
    await waitFor(() => {
      expect(floating).toHaveAttribute("data-state", "shown");
    });
  });

  it("opens the phone menu with the signs first, above the chapters", async () => {
    renderAt("/en/speed/limits");
    fireEvent.click(await screen.findByRole("button", { name: "Open menu" }));

    const menu = within(screen.getByRole("dialog")).getByRole("navigation", { name: "Chapters" });
    const links = within(menu).getAllByRole("link");
    expect(links[0]).toHaveTextContent("Road signs");
    expect(links[0]).toHaveTextContent("All signs by category, plus a quiz");
    // Only once: not again at the end.
    expect(links.filter((link) => link.getAttribute("href") === "/en/signs")).toHaveLength(1);
  });
});
