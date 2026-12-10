import { Link } from "react-router";

interface PrevNextNavProps {
  label: string;
  previousLabel: string;
  nextLabel: string;
  /** Where each arrow goes; none at either end of the list, which doesn't wrap. */
  previousTo: string | undefined;
  nextTo: string | undefined;
  /** Shown between the two arrows, e.g. "3 of 25". */
  position?: string;
  /** Keep the page's scroll position (links inside the sign popup). */
  preventScrollReset?: boolean;
}

/** Blue ← and → buttons to the previous and next item, named for screen readers. */
export function PrevNextNav({
  label,
  previousLabel,
  nextLabel,
  previousTo,
  nextTo,
  position,
  preventScrollReset = false,
}: PrevNextNavProps) {
  return (
    <nav aria-label={label} className="flex flex-none items-center gap-2">
      <ArrowButton to={previousTo} label={previousLabel} rel="prev" keep={preventScrollReset} />
      {position && <span className="px-1 text-sm text-muted tabular-nums">{position}</span>}
      <ArrowButton to={nextTo} label={nextLabel} rel="next" keep={preventScrollReset} />
    </nav>
  );
}

/** A blue pill like the tutor button; greyed out (not a link) at either end of the list. */
function ArrowButton({
  to,
  label,
  rel,
  keep,
}: {
  to: string | undefined;
  label: string;
  rel: "prev" | "next";
  keep: boolean;
}) {
  const arrow = (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
      <path
        d={rel === "next" ? "M3 9h11M10 4.5 14.5 9 10 13.5" : "M15 9H4M8 4.5 3.5 9 8 13.5"}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.25"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
  const shape =
    "flex h-11 w-14 flex-none items-center justify-center rounded-full border-2 border-white ring-2";
  if (!to) {
    return (
      <span
        role="link"
        aria-disabled="true"
        aria-label={label}
        className={`${shape} bg-chip text-muted ring-line`}
      >
        {arrow}
      </span>
    );
  }
  return (
    <Link
      to={to}
      rel={rel}
      preventScrollReset={keep}
      aria-label={label}
      className={`${shape} bg-sign-blue text-white no-underline shadow-md ring-sign-blue/20 transition-colors hover:bg-sign-blue-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sign-blue`}
    >
      {arrow}
    </Link>
  );
}
