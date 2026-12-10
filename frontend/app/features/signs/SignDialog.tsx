import { type KeyboardEvent, type ReactNode, useEffect, useLayoutEffect, useRef } from "react";
import { Link, useNavigate } from "react-router";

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
  children: ReactNode;
}

/**
 * A sign as a popup over its category page. A modal <dialog> gives focus trapping, Esc and
 * an inert page behind it natively. The pre-rendered HTML has it open (readable before
 * scripts run); once mounted it is reopened as a modal. Closing goes back to the category
 * page and keeps its scroll position; ← and → move to the previous and next sign.
 */
export function SignDialog({
  labelledBy,
  closeTo,
  closeLabel,
  previousTo,
  nextTo,
  resetKey,
  children,
}: SignDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const navigate = useNavigate();
  // Our own close() calls fire "close" too (later, as a task): don't treat them as the user's.
  const ownCloses = useRef(0);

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
      <div className="relative">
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
      </div>
    </dialog>
  );
}
