import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";

import type { Language } from "~/i18n/languages";
import { normalizePath, signsPath } from "~/lib/paths";

/** A small warning-sign icon (white triangle with "!"), swaying to catch the eye. */
export function WarningSignIcon({ size = 20 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="animate-sign-sway flex-none"
    >
      <path
        d="M12 2.5 22.5 20.5H1.5Z"
        fill="#fff"
        stroke="#fff"
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <path d="M12 6.8 18.8 18.6H5.2Z" fill="var(--color-accent)" />
      <path d="M12 9.6v4.6" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="12" cy="16.6" r="1.25" fill="#fff" />
    </svg>
  );
}

/**
 * The orange "Road signs" button: in the header, in the sidebar and on small screens.
 * A soft orange glow pulses around it (none when the reader asks for reduced motion).
 */
export function SignsButton({
  lang,
  current = false,
  onNavigate,
  className = "",
}: {
  lang: Language;
  current?: boolean;
  onNavigate?: () => void;
  className?: string;
}) {
  const { t } = useTranslation();
  return (
    <Link
      to={signsPath(lang)}
      onClick={onNavigate}
      aria-current={current ? "page" : undefined}
      className={`btn-accent animate-attention gap-2 ${className}`}
    >
      <WarningSignIcon />
      <span>{t("nav.signs")}</span>
    </Link>
  );
}

/**
 * The phone menu's first entry: a large orange card to the signs, above the chapters.
 */
export function SignsCard({
  lang,
  current = false,
  onNavigate,
}: {
  lang: Language;
  current?: boolean;
  onNavigate?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Link
      to={signsPath(lang)}
      onClick={onNavigate}
      aria-current={current ? "page" : undefined}
      className="btn-accent animate-attention w-full justify-start gap-3.5 px-4 py-3.5 text-left"
    >
      <span className="flex size-11 flex-none items-center justify-center rounded-xl bg-white/20">
        <WarningSignIcon size={28} />
      </span>
      <span className="flex min-w-0 flex-col">
        <span className="text-lg leading-tight">{t("nav.signs")}</span>
        <span className="text-sm leading-snug font-semibold text-white/85">
          {t("nav.signsTagline")}
        </span>
      </span>
    </Link>
  );
}

/**
 * Whether the floating button shows: it slides away while the reader scrolls down, and
 * comes back on scrolling up, near the top and at the end of the page.
 */
function useShownWhileScrollingUp(): boolean {
  const [shown, setShown] = useState(true);
  useEffect(() => {
    let last = window.scrollY;
    let frame = 0;
    const update = () => {
      frame = 0;
      const y = window.scrollY;
      const atEnd = y + window.innerHeight >= document.documentElement.scrollHeight - 48;
      if (atEnd || y < 80) setShown(true);
      else if (y > last + 6) setShown(false);
      else if (y < last - 6) setShown(true);
      if (Math.abs(y - last) > 6) last = y;
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, []);
  return shown;
}

/**
 * On phones the header has no room for the signs button, so it floats at the bottom
 * right: hidden while scrolling down, back when scrolling up, and not on the sign pages.
 */
export function FloatingSignsButton({ lang }: { lang: Language }) {
  const { t } = useTranslation();
  const shown = useShownWhileScrollingUp();
  const [focused, setFocused] = useState(false);
  const onSignPages = normalizePath(useLocation().pathname).startsWith(signsPath(lang));
  if (onSignPages) return null;
  const visible = shown || focused;
  return (
    <div
      data-testid="floating-signs"
      data-state={visible ? "shown" : "hidden"}
      className={`fixed right-4 bottom-[max(1rem,env(safe-area-inset-bottom))] z-30 transition-[translate,opacity] duration-300 ease-out motion-reduce:transition-none md:hidden ${
        visible ? "translate-y-0 opacity-100" : "pointer-events-none translate-y-[150%] opacity-0"
      }`}
    >
      <Link
        to={signsPath(lang)}
        onFocus={() => {
          setFocused(true);
        }}
        onBlur={() => {
          setFocused(false);
        }}
        className="btn-accent animate-attention gap-2.5 rounded-full px-5 py-3 text-base shadow-[0_10px_24px_-8px_rgb(242_113_28/0.8)]"
      >
        <WarningSignIcon size={22} />
        <span>{t("nav.signs")}</span>
      </Link>
    </div>
  );
}
