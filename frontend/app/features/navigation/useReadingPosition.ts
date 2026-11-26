import { useEffect, useState } from "react";

/** How far down the page the reader is (0-100), and which heading they are reading. */
export function useReadingPosition(headingIds: readonly string[]): {
  progress: number;
  activeId: string | null;
} {
  const [state, setState] = useState<{ progress: number; activeId: string | null }>({
    progress: 0,
    activeId: headingIds[0] ?? null,
  });
  const key = headingIds.join(" ");

  useEffect(() => {
    const ids = key ? key.split(" ") : [];
    let frame = 0;
    const update = () => {
      frame = 0;
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      const progress =
        scrollable > 0 ? Math.min(100, Math.round((100 * window.scrollY) / scrollable)) : 100;
      // The heading being read: the last one whose top has passed under the sticky header.
      let activeId = ids[0] ?? null;
      for (const id of ids) {
        const element = document.getElementById(id);
        if (element && element.getBoundingClientRect().top <= 140) activeId = id;
      }
      setState({ progress, activeId });
    };
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    schedule();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [key]);

  return state;
}
