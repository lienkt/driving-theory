import { type RefObject, useEffect, useRef } from "react";

import { prefersReducedMotion } from "~/features/signs/swipe";

/** The nearest ancestor that scrolls on its own: the sidebar's box, or the menu's. */
export function scrollParent(element: HTMLElement): HTMLElement | null {
  for (let parent = element.parentElement; parent; parent = parent.parentElement) {
    const { overflowY } = getComputedStyle(parent);
    const scrolls = overflowY === "auto" || overflowY === "scroll";
    if (scrolls && parent.scrollHeight > parent.clientHeight) return parent;
  }
  return null;
}

/** The scroll position of `container` that puts `target` in its middle, within bounds. */
export function centredTop(container: HTMLElement, target: HTMLElement): number {
  const box = container.getBoundingClientRect();
  const item = target.getBoundingClientRect();
  const top = item.top - box.top + container.scrollTop - (container.clientHeight - item.height) / 2;
  return Math.round(Math.max(0, Math.min(top, container.scrollHeight - container.clientHeight)));
}

/**
 * Keeps the current entry of the sidebar in the middle of its scroll box: the section
 * being read (aria-current="location"), else the page (aria-current="page"). Runs when
 * `key` changes; only the sidebar's box scrolls, never the page. On arrival it jumps;
 * afterwards it glides, unless the reader prefers reduced motion. While the pointer is
 * over the sidebar or focus is in it, it stays put: the reader is using it.
 */
export function useKeepCurrentInView(root: RefObject<HTMLElement | null>, key: string): void {
  const inUse = useRef(false);
  const arrived = useRef(false);

  useEffect(() => {
    const element = root.current;
    if (!element) return;
    let pointerIn = false;
    let focusIn = false;
    const update = () => {
      inUse.current = pointerIn || focusIn;
    };
    const enter = () => {
      pointerIn = true;
      update();
    };
    const leave = () => {
      pointerIn = false;
      update();
    };
    const focus = () => {
      focusIn = true;
      update();
    };
    const blur = (event: FocusEvent) => {
      focusIn = element.contains(event.relatedTarget as Node | null);
      update();
    };
    element.addEventListener("pointerenter", enter);
    element.addEventListener("pointerleave", leave);
    element.addEventListener("focusin", focus);
    element.addEventListener("focusout", blur);
    return () => {
      element.removeEventListener("pointerenter", enter);
      element.removeEventListener("pointerleave", leave);
      element.removeEventListener("focusin", focus);
      element.removeEventListener("focusout", blur);
    };
  }, [root]);

  useEffect(() => {
    // A frame later: the menu that holds the sidebar on phones opens after it mounts.
    const frame = requestAnimationFrame(() => {
      const element = root.current;
      if (!element || inUse.current) return;
      const target =
        element.querySelector<HTMLElement>('[aria-current="location"]') ??
        element.querySelector<HTMLElement>('[aria-current="page"]');
      const container = target && scrollParent(element);
      if (!target || !container) return;
      const smooth = arrived.current && !prefersReducedMotion();
      arrived.current = true;
      container.scrollTo({
        top: centredTop(container, target),
        behavior: smooth ? "smooth" : "auto",
      });
    });
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [root, key]);
}
