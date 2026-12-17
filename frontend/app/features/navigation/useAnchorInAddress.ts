import { useEffect, useSyncExternalStore } from "react";

// The line under the sticky header that counts as "being read" (as in useReadingPosition).
const READING_LINE = 140;
// The address changes once scrolling settles: cheaper, and browsers limit how often a
// page may rewrite its address (Safari: 100 times in 30 seconds).
const SETTLE_MS = 200;
const HASH_EVENT = "vroomie:hash";

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  window.addEventListener("popstate", onChange);
  window.addEventListener(HASH_EVENT, onChange);
  return () => {
    window.removeEventListener("hashchange", onChange);
    window.removeEventListener("popstate", onChange);
    window.removeEventListener(HASH_EVENT, onChange);
  };
}

/** The address's "#…" as it is now, also after useAnchorInAddress changed it. "" when pre-rendered. */
export function useAddressHash(): string {
  return useSyncExternalStore(
    subscribe,
    () => window.location.hash,
    () => "",
  );
}

/** Changes the "#…" in place: no new history entry, so Back still leaves the page. */
function replaceHash(id: string | null) {
  const { pathname, search } = window.location;
  window.history.replaceState(
    window.history.state,
    "",
    `${pathname}${search}${id ? `#${id}` : ""}`,
  );
  window.dispatchEvent(new Event(HASH_EVENT));
}

/**
 * Where to go when the address names an anchor this page lacks; the texts number a few
 * paragraphs differently per language. Tries the same paragraph without its repeat number
 * ("2.12-2" -> "2.12"), then the paragraph it belongs to ("10.1.3" -> "10.1"), then the
 * article ("59.19" -> "art-59", "art-16-2" -> "art-16"). Null when nothing fits.
 */
export function fallbackAnchor(wanted: string, ids: readonly string[]): string | null {
  const candidates: string[] = [];
  const paragraph = /^(\d+(?:\.\d+)+)(?:-\d+)?$/.exec(wanted)?.[1];
  if (paragraph) {
    const parts = paragraph.split(".");
    for (let length = parts.length; length >= 2; length -= 1) {
      candidates.push(parts.slice(0, length).join("."));
    }
    candidates.push(`art-${parts[0] ?? ""}`);
  } else {
    // "art-16-2-2" (a repeated heading) -> "art-16-2" -> "art-16".
    for (let shorter = wanted; /-\d+$/.test(shorter);) {
      shorter = shorter.replace(/-\d+$/, "");
      candidates.push(shorter);
    }
  }
  return candidates.find((candidate) => candidate !== wanted && ids.includes(candidate)) ?? null;
}

/** The last anchor whose top has passed the reading line; null above the first one. */
function anchorBeingRead(elements: readonly HTMLElement[]): string | null {
  // The anchors are in page order, so their tops only grow: a binary search will do.
  let low = 0;
  let high = elements.length - 1;
  let found: string | null = null;
  while (low <= high) {
    const middle = (low + high) >> 1;
    const element = elements[middle];
    if (!element) break;
    if (element.getBoundingClientRect().top <= READING_LINE) {
      found = element.id;
      low = middle + 1;
    } else {
      high = middle - 1;
    }
  }
  return found;
}

function decodedHash(): string {
  try {
    return decodeURIComponent(window.location.hash.slice(1));
  } catch {
    return "";
  }
}

/**
 * Keeps the address at the paragraph or heading being read ("…/lesson/#2.12"), so the
 * language switcher can open the other language at the same place, and a copied link
 * points there. `ids` are the page's anchors in order (markdownAnchors).
 */
export function useAnchorInAddress(ids: readonly string[]): void {
  const key = ids.join(" ");

  useEffect(() => {
    const anchors = key ? key.split(" ") : [];

    // Arrived with an anchor this language lacks: go to the nearest one it has.
    const wanted = decodedHash();
    if (wanted && !document.getElementById(wanted)) {
      const fallback = fallbackAnchor(wanted, anchors);
      if (fallback) {
        document.getElementById(fallback)?.scrollIntoView();
        replaceHash(fallback);
      }
    }

    let timer: ReturnType<typeof setTimeout> | undefined;
    const update = () => {
      timer = undefined;
      const elements = anchors.flatMap((id) => document.getElementById(id) ?? []);
      const current = anchorBeingRead(elements);
      if (current !== (decodedHash() || null)) replaceHash(current);
    };
    // Only scrolling moves the anchor: on arrival the address already says where we are.
    const schedule = () => {
      if (timer) clearTimeout(timer);
      timer = setTimeout(update, SETTLE_MS);
    };
    window.addEventListener("scroll", schedule, { passive: true });
    return () => {
      window.removeEventListener("scroll", schedule);
      if (timer) clearTimeout(timer);
    };
  }, [key]);
}
