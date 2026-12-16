/**
 * Swiping between signs in the sign popup on touch screens (SignDialog). Left shows the next
 * sign and right the previous one, like flipping through photos.
 */

/** How far, in CSS pixels, a finger must travel sideways to count as a swipe. */
export const SWIPE_DISTANCE = 50;
/** A swipe must be clearly sideways: this many times wider than it is tall. */
const SIDEWAYS_RATIO = 1.5;

export type SwipeDirection = "next" | "previous";

/** What a finger movement of (dx, dy) pixels asks for, or null if it isn't a swipe. */
export function swipeDirection(dx: number, dy: number): SwipeDirection | null {
  if (Math.abs(dx) < SWIPE_DISTANCE) return null;
  if (Math.abs(dx) <= Math.abs(dy) * SIDEWAYS_RATIO) return null;
  return dx < 0 ? "next" : "previous";
}

/** Whether a movement of (dx, dy) pixels so far looks sideways (decided after a few pixels). */
export function isSideways(dx: number, dy: number): boolean {
  return Math.abs(dx) > Math.abs(dy) * SIDEWAYS_RATIO;
}

/*
 * The hint "swipe left or right" shows on touch screens until the visitor has swiped once,
 * on at most HINT_LIMIT visits (page loads). Both are remembered in localStorage; when
 * storage is unavailable (private browsing, blocked cookies) the hint simply shows.
 *
 * It is a tiny external store for React's useSyncExternalStore: the server snapshot is
 * false, so the pre-rendered HTML never has the hint and desktop visitors never see it.
 */
const SWIPED_KEY = "vroomie.signSwipe.done";
const VISITS_KEY = "vroomie.signSwipe.hintVisits";
export const HINT_LIMIT = 5;

function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Storage unavailable: nothing to remember.
  }
}

function matches(query: string): boolean {
  return typeof window.matchMedia === "function" && window.matchMedia(query).matches;
}

/** A finger (or pen) is the main way to point: a phone or tablet. */
export const isTouchScreen = () => matches("(pointer: coarse)");

/** The visitor asked their device to reduce motion: no sliding while swiping. */
export const prefersReducedMotion = () => matches("(prefers-reduced-motion: reduce)");

const listeners = new Set<() => void>();
let eligibleThisVisit: boolean | undefined;
let swipedThisVisit = false;
let visitCounted = false;

function eligible(): boolean {
  eligibleThisVisit ??=
    isTouchScreen() &&
    !readStorage(SWIPED_KEY) &&
    Number(readStorage(VISITS_KEY) ?? "0") < HINT_LIMIT;
  return eligibleThisVisit && !swipedThisVisit;
}

export function subscribeSwipeHint(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
export const swipeHintSnapshot = () => eligible();
export const swipeHintServerSnapshot = () => false;

/** Count this visit towards HINT_LIMIT, once, when the hint is first shown. */
export function countSwipeHintVisit(): void {
  if (visitCounted || !eligible()) return;
  visitCounted = true;
  writeStorage(VISITS_KEY, String(Number(readStorage(VISITS_KEY) ?? "0") + 1));
}

/** The visitor swiped: they know, so the hint goes away for good. */
export function recordSwipe(): void {
  writeStorage(SWIPED_KEY, "1");
  swipedThisVisit = true;
  for (const listener of listeners) listener();
}

/** Tests only: forget what this visit has decided, as a new page load would. */
export function resetSwipeHintForTests(): void {
  eligibleThisVisit = undefined;
  swipedThisVisit = false;
  visitCounted = false;
}
