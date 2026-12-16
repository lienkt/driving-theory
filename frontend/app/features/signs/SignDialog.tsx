import {
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { Link, useNavigate } from "react-router";

import {
  countSwipeHintVisit,
  isSideways,
  prefersReducedMotion,
  recordSwipe,
  subscribeSwipeHint,
  swipeDirection,
  swipeHintServerSnapshot,
  swipeHintSnapshot,
} from "./swipe";

interface SwipeState {
  pointerId: number;
  x: number;
  y: number;
  /** Decided after the first few pixels: sideways is a swipe, up/down is a scroll. */
  axis: "x" | "y" | null;
  reducedMotion: boolean;
}

interface SignDialogProps {
  /** Id of the sign's heading, which names the dialog. */
  labelledBy: string;
  /** The category page under the popup: where closing goes. */
  closeTo: string;
  closeLabel: string;
  previousTo?: string;
  nextTo?: string;
  /** Changes when another sign is shown: the popup scrolls back to the top. */
  resetKey: string;
  /** "Swipe left or right…", shown on touch screens until the visitor has swiped. */
  swipeHint: string;
  children: ReactNode;
}

/**
 * A sign as a popup over its category page. A modal <dialog> gives focus trapping, Esc and
 * an inert page behind it natively. The pre-rendered HTML has it open (readable before
 * scripts run); once mounted it is reopened as a modal. Closing goes back to the category
 * page and keeps its scroll position; ← and → move to the previous and next sign, and so
 * does swiping left or right on a touch screen (swipe.ts).
 */
export function SignDialog({
  labelledBy,
  closeTo,
  closeLabel,
  previousTo,
  nextTo,
  resetKey,
  swipeHint,
  children,
}: SignDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const navigate = useNavigate();
  // Our own close() calls fire "close" too (later, as a task): don't treat them as the user's.
  const ownCloses = useRef(0);
  const swipe = useRef<SwipeState | null>(null);
  // How far the sign follows the finger while swiping; 0 springs it back.
  const [offset, setOffset] = useState(0);
  const [dragging, setDragging] = useState(false);
  const hasNeighbours = Boolean(previousTo ?? nextTo);
  const hintAllowed = useSyncExternalStore(
    subscribeSwipeHint,
    swipeHintSnapshot,
    swipeHintServerSnapshot,
  );
  const showHint = hintAllowed && hasNeighbours;

  useLayoutEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (element.open) {
      ownCloses.current += 1;
      element.close();
    }
    element.showModal();
  }, []);

  useEffect(() => {
    if (dialog.current) dialog.current.scrollTop = 0;
  }, [resetKey]);

  useEffect(() => {
    if (showHint) countSwipeHintVisit();
  }, [showHint]);

  const goTo = (to: string) => {
    void navigate(to, { preventScrollReset: true });
  };

  const onKeyDown = (event: KeyboardEvent<HTMLDialogElement>) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const target = event.target as HTMLElement;
    if (target.closest("input, textarea, select, [contenteditable='true']")) return;
    const to =
      event.key === "ArrowLeft" ? previousTo : event.key === "ArrowRight" ? nextTo : undefined;
    if (!to) return;
    event.preventDefault();
    goTo(to);
  };

  const resetSwipe = () => {
    swipe.current = null;
    setDragging(false);
    setOffset(0);
  };

  // Touch and pen only: a mouse drag selects text, as on any page.
  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (event.pointerType === "mouse" || !event.isPrimary || !hasNeighbours) return;
    swipe.current = {
      pointerId: event.pointerId,
      x: event.clientX,
      y: event.clientY,
      axis: null,
      reducedMotion: prefersReducedMotion(),
    };
  };

  const onPointerMove = (event: PointerEvent<HTMLDivElement>) => {
    const state = swipe.current;
    if (state?.pointerId !== event.pointerId) return;
    const dx = event.clientX - state.x;
    const dy = event.clientY - state.y;
    if (state.axis === null) {
      if (Math.hypot(dx, dy) < 10) return;
      state.axis = isSideways(dx, dy) ? "x" : "y";
      if (state.axis === "x") setDragging(true);
    }
    if (state.axis !== "x" || state.reducedMotion) return;
    // At either end of the list the sign only gives a little, then springs back.
    const canGo = dx < 0 ? nextTo : previousTo;
    setOffset(canGo ? dx : dx / 4);
  };

  const onPointerUp = (event: PointerEvent<HTMLDivElement>) => {
    const state = swipe.current;
    if (state?.pointerId !== event.pointerId) return;
    resetSwipe();
    if (state.axis !== "x") return;
    const direction = swipeDirection(event.clientX - state.x, event.clientY - state.y);
    const to = direction === "next" ? nextTo : direction === "previous" ? previousTo : undefined;
    if (!to) return;
    recordSwipe();
    goTo(to);
  };

  return (
    <dialog
      ref={dialog}
      open
      aria-labelledby={labelledBy}
      onClose={() => {
        if (ownCloses.current > 0) {
          ownCloses.current -= 1;
          return;
        }
        goTo(closeTo); // Esc
      }}
      onClick={(event) => {
        // A click on the dialog itself (not its content) is a click on the backdrop.
        if (event.target === event.currentTarget) goTo(closeTo);
      }}
      onKeyDown={onKeyDown}
      className="fixed inset-0 z-50 m-auto h-fit max-h-[calc(100dvh-1.5rem)] w-[min(50rem,calc(100vw-1.5rem))] max-w-none overflow-y-auto overscroll-contain rounded-2xl bg-white p-0 text-ink shadow-2xl backdrop:bg-asphalt/60"
    >
      {/* pan-y: the browser keeps up-and-down scrolling; sideways movement is ours. */}
      <div
        className={`relative touch-pan-y ${dragging ? "" : "transition-transform duration-200 ease-out"}`}
        style={offset ? { transform: `translateX(${String(offset)}px)` } : undefined}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={resetSwipe}
      >
        <Link
          to={closeTo}
          preventScrollReset
          aria-label={closeLabel}
          className="absolute top-3 right-3 z-10 flex size-11 items-center justify-center rounded-lg bg-chip text-ink no-underline hover:bg-line"
        >
          <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
            <path
              d="M4 4l10 10M14 4L4 14"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
            />
          </svg>
        </Link>
        {children}
        {showHint && (
          <p className="pointer-events-none sticky bottom-3 mx-auto mb-3 flex w-fit max-w-[calc(100%-2rem)] items-center gap-2 rounded-full bg-asphalt/85 px-4 py-2 text-center text-sm font-medium text-white shadow-lg">
            <span aria-hidden="true">‹</span>
            {swipeHint}
            <span aria-hidden="true">›</span>
          </p>
        )}
      </div>
    </dialog>
  );
}
