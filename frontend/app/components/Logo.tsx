/** Blue information-sign square with a road and its centre line. Decorative: the site name sits beside it. */
export function Logo({ size = 36 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" aria-hidden="true" className="flex-none">
      <rect x="1" y="1" width="34" height="34" rx="7" fill="#0a4fa3" />
      <rect
        x="4"
        y="4"
        width="28"
        height="28"
        rx="4.5"
        fill="none"
        stroke="#fff"
        strokeWidth="1.6"
      />
      <path d="M11 28 L16 9 M25 28 L20 9" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
      <path
        d="M18 27v-3 M18 20.5v-2.5 M18 15v-2"
        stroke="#fff"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  );
}
