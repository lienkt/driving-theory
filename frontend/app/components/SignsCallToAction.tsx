import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import type { Language } from "~/i18n/languages";
import { signsPath } from "~/lib/paths";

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
