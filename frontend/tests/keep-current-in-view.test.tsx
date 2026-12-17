import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useRef } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { centredTop, useKeepCurrentInView } from "~/features/navigation/useKeepCurrentInView";

// A sidebar box 300 px high holding 20 entries of 40 px (800 px of content).
const ENTRY = 40;
const BOX = 300;
const ids = Array.from({ length: 20 }, (_, i) => `s${String(i)}`);

function Sidebar({ active }: { active: string }) {
  const nav = useRef<HTMLElement>(null);
  useKeepCurrentInView(nav, active);
  return (
    <div data-testid="box" style={{ overflowY: "auto" }}>
      <nav ref={nav}>
        {ids.map((id) => (
          <a key={id} href={`#${id}`} aria-current={id === active ? "location" : undefined}>
            {id}
          </a>
        ))}
      </nav>
    </div>
  );
}

describe("the sidebar follows the reader", () => {
  let scrollTo: ReturnType<typeof vi.fn>;
  let windowScroll: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    scrollTo = vi.fn();
    HTMLElement.prototype.scrollTo = scrollTo as unknown as typeof HTMLElement.prototype.scrollTo;
    windowScroll = vi.spyOn(window, "scrollTo").mockImplementation(() => undefined);
    vi.spyOn(HTMLElement.prototype, "scrollHeight", "get").mockImplementation(function (
      this: HTMLElement,
    ) {
      return this.dataset.testid === "box" ? ids.length * ENTRY : 0;
    });
    vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockImplementation(function (
      this: HTMLElement,
    ) {
      return this.dataset.testid === "box" ? BOX : 0;
    });
    // The box is unscrolled at the top of the screen; entry i is at i × 40 px.
    vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (
      this: HTMLElement,
    ) {
      const index = ids.indexOf(this.textContent);
      const top = this.tagName === "A" ? index * ENTRY : 0;
      return { top, height: this.tagName === "A" ? ENTRY : BOX } as DOMRect;
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    Reflect.deleteProperty(window, "matchMedia");
  });

  it("puts the current section in the middle of the box, never scrolling the page", async () => {
    const { rerender } = render(<Sidebar active="s10" />);
    // Entry 10 at 400 px: 400 - (300 - 40) / 2 = 270. On arrival it jumps.
    await waitFor(() => {
      expect(scrollTo).toHaveBeenCalledWith({ top: 270, behavior: "auto" });
    });
    expect(scrollTo.mock.contexts[0]).toBe(screen.getByTestId("box"));

    rerender(<Sidebar active="s12" />);
    await waitFor(() => {
      expect(scrollTo).toHaveBeenLastCalledWith({ top: 350, behavior: "smooth" });
    });
    expect(windowScroll).not.toHaveBeenCalled();
  });

  it("stays within the box at the start and the end", () => {
    const box = document.createElement("div");
    box.dataset.testid = "box";
    const first = document.createElement("a");
    first.textContent = "s0";
    const last = document.createElement("a");
    last.textContent = "s19";
    expect(centredTop(box, first)).toBe(0);
    expect(centredTop(box, last)).toBe(ids.length * ENTRY - BOX);
  });

  it("jumps instead of gliding when the reader prefers reduced motion", async () => {
    window.matchMedia = ((query: string) => ({
      matches: query === "(prefers-reduced-motion: reduce)",
    })) as unknown as typeof window.matchMedia;
    const { rerender } = render(<Sidebar active="s10" />);
    await waitFor(() => {
      expect(scrollTo).toHaveBeenCalledTimes(1);
    });
    rerender(<Sidebar active="s12" />);
    await waitFor(() => {
      expect(scrollTo).toHaveBeenLastCalledWith({ top: 350, behavior: "auto" });
    });
  });

  it("stays put while the pointer is over the sidebar", async () => {
    const { rerender } = render(<Sidebar active="s10" />);
    await waitFor(() => {
      expect(scrollTo).toHaveBeenCalledTimes(1);
    });

    fireEvent.pointerEnter(screen.getByRole("navigation"));
    rerender(<Sidebar active="s14" />);
    await new Promise((resolve) => requestAnimationFrame(resolve));
    expect(scrollTo).toHaveBeenCalledTimes(1);

    fireEvent.pointerLeave(screen.getByRole("navigation"));
    rerender(<Sidebar active="s15" />);
    await waitFor(() => {
      expect(scrollTo).toHaveBeenCalledTimes(2);
    });
  });
});
