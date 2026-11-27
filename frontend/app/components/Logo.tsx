/**
 * Vroomie, the mascot: a chubby little blue car with big eyes on its windscreen, pink
 * cheeks, a smile, yellow headlights and a tiny Belgian flag on its antenna, on a soft
 * blue disc. Decorative: the site name sits beside it (or is given to screen readers).
 */
export function Logo({ size = 48, disc = true }: { size?: number; disc?: boolean }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" className="flex-none">
      {disc && <circle cx="32" cy="32" r="31" fill="#ebf0ff" />}
      {/* Antenna and flag. */}
      <path d="M43.5 16 46.5 6.5" stroke="#141a33" strokeWidth="1.5" strokeLinecap="round" />
      <rect x="46.2" y="5" width="2.6" height="5" rx="0.6" fill="#1c1c1c" />
      <rect x="48.8" y="5" width="2.6" height="5" fill="#fdda24" />
      <rect x="51.4" y="5" width="2.6" height="5" rx="0.6" fill="#ef3340" />
      {/* Body and roof. */}
      <path d="M18 31 Q19 15.5 32 15 Q45 15.5 46 31 Z" fill="#2546d4" />
      <rect x="9" y="28" width="46" height="20" rx="10" fill="#2546d4" />
      {/* Windscreen with big eyes. */}
      <path d="M21.5 29.5 Q22.5 19.2 32 18.7 Q41.5 19.2 42.5 29.5 Z" fill="#dce6ff" />
      <circle cx="27.6" cy="24.8" r="3.3" fill="#141a33" />
      <circle cx="36.4" cy="24.8" r="3.3" fill="#141a33" />
      <circle cx="28.8" cy="23.6" r="1.15" fill="#fff" />
      <circle cx="37.6" cy="23.6" r="1.15" fill="#fff" />
      {/* Headlights, cheeks, smile. */}
      <circle cx="14.5" cy="34" r="2.6" fill="#ffd54a" />
      <circle cx="49.5" cy="34" r="2.6" fill="#ffd54a" />
      <ellipse cx="20" cy="40.5" rx="2.8" ry="1.7" fill="#ff9db0" />
      <ellipse cx="44" cy="40.5" rx="2.8" ry="1.7" fill="#ff9db0" />
      <path
        d="M27.5 38.5 Q32 43 36.5 38.5"
        fill="none"
        stroke="#fff"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      {/* Wheels. */}
      <circle cx="20" cy="48" r="5.6" fill="#141a33" />
      <circle cx="44" cy="48" r="5.6" fill="#141a33" />
      <circle cx="20" cy="48" r="2.2" fill="#cbd2e3" />
      <circle cx="44" cy="48" r="2.2" fill="#cbd2e3" />
    </svg>
  );
}

/**
 * Mascot and wordmark: "vroomie" in lower case, its two o's orange like wheels, over a
 * small "Belgian theory" line. The brand name is the same in every language; screen
 * readers get `name` instead.
 */
export function BrandLogo({ name }: { name: string }) {
  return (
    <span className="flex min-w-0 items-center gap-2 sm:gap-2.5">
      <span className="flex size-10 flex-none transition-transform hover:-rotate-6 sm:size-12 [&>svg]:size-full">
        <Logo />
      </span>
      <span className="sr-only">{name}</span>
      <span aria-hidden="true" className="flex min-w-0 flex-col leading-none">
        <span className="font-display text-[1.375rem] font-black tracking-tight text-ink sm:text-[1.75rem]">
          vr<span className="text-accent">oo</span>mie
        </span>
        <span className="mt-0.5 font-display text-[0.5625rem] font-extrabold tracking-[0.22em] text-sign-blue uppercase sm:text-[0.6875rem]">
          Belgian theory
        </span>
      </span>
    </span>
  );
}
