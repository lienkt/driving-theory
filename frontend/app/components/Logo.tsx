/**
 * The RoadReady mark: a rounded royal-blue tile with a road running into the distance,
 * an orange dashed centre line and the Belgian colours along the bottom. Decorative: the
 * site name sits beside it (or is given to screen readers by the wordmark).
 */
export function Logo({ size = 44 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true" className="flex-none">
      <defs>
        <linearGradient id="rr-tile" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#3459e6" />
          <stop offset="1" stopColor="#1a32a6" />
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="46" height="46" rx="11" fill="url(#rr-tile)" />
      <rect
        x="2.5"
        y="2.5"
        width="43"
        height="43"
        rx="9.5"
        fill="none"
        stroke="#fff"
        strokeOpacity="0.18"
      />
      {/* The road: two edges meeting near the horizon. */}
      <path d="M10 37 L21.5 10 h5 L38 37 Z" fill="#fff" />
      <path d="M14.5 37 L23 13 h2 L33.5 37 Z" fill="#2546d4" fillOpacity="0.12" />
      {/* Orange dashed centre line, longer as it comes closer. */}
      <path
        d="M24 13.5v3.2 M24 20v4.4 M24 28v6.5"
        stroke="#f2711c"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      {/* Belgian colours. */}
      <rect x="11" y="40" width="8.6" height="2.6" rx="1.3" fill="#1c1c1c" />
      <rect x="19.7" y="40" width="8.6" height="2.6" rx="1.3" fill="#fdda24" />
      <rect x="28.4" y="40" width="8.6" height="2.6" rx="1.3" fill="#ef3340" />
    </svg>
  );
}

/**
 * Mark and two-line wordmark: ROAD (navy) READY (orange) over BELGIUM (blue, spaced out),
 * smaller on narrow screens. The brand name is the same in every language; screen readers
 * get `name` instead.
 */
export function BrandLogo({ name }: { name: string }) {
  return (
    <span className="flex min-w-0 items-center gap-2.5 sm:gap-3">
      <span className="flex size-9 flex-none sm:size-11 [&>svg]:size-full">
        <Logo />
      </span>
      <span className="sr-only">{name}</span>
      <span
        aria-hidden="true"
        className="flex min-w-0 flex-col font-display leading-none font-extrabold uppercase"
      >
        <span className="text-[0.9375rem] tracking-[0.02em] sm:text-[1.375rem] sm:tracking-[0.04em]">
          <span className="text-ink">Road</span>
          <span className="text-accent">Ready</span>
        </span>
        <span className="mt-1 text-[0.5625rem] tracking-[0.3em] text-sign-blue sm:text-[0.8125rem] sm:tracking-[0.42em]">
          Belgium
        </span>
      </span>
    </span>
  );
}
