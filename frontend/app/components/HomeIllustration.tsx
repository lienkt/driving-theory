import { Logo } from "~/components/Logo";

/** A small road sign floating beside the road: a warning triangle, a no-entry disc or "P". */
export function FloatingSign({
  kind,
  className,
}: {
  kind: "warning" | "no-entry" | "parking";
  className: string;
}) {
  return (
    <svg
      viewBox="0 0 40 40"
      aria-hidden="true"
      className={`animate-bob absolute drop-shadow-md ${className}`}
    >
      {kind === "warning" && (
        <>
          <path
            d="M20 3 38 35H2Z"
            fill="#fff"
            stroke="#e53950"
            strokeWidth="4"
            strokeLinejoin="round"
          />
          <path d="M20 14v9" stroke="#141a33" strokeWidth="3.4" strokeLinecap="round" />
          <circle cx="20" cy="28.5" r="2" fill="#141a33" />
        </>
      )}
      {kind === "no-entry" && (
        <>
          <circle cx="20" cy="20" r="18" fill="#e53950" />
          <rect x="8" y="16.5" width="24" height="7" rx="2" fill="#fff" />
        </>
      )}
      {kind === "parking" && (
        <>
          <rect x="3" y="3" width="34" height="34" rx="8" fill="#2546d4" />
          <path
            d="M15 29V11h6.5a5.5 5.5 0 0 1 0 11H15"
            fill="none"
            stroke="#fff"
            strokeWidth="4"
            strokeLinejoin="round"
          />
        </>
      )}
    </svg>
  );
}

/**
 * The home page picture: Vroomie on a winding road with an orange centre line, small
 * clouds and road signs floating around. Decorative only.
 */
export function HomeIllustration() {
  return (
    <div
      aria-hidden="true"
      className="relative aspect-[4/3] w-full max-w-[30rem] overflow-hidden rounded-[2rem] bg-gradient-to-br from-[#dfe8ff] via-[#eef3ff] to-[#fff1e6] shadow-[inset_0_0_0_1px_rgb(37_70_212/0.08)]"
    >
      <svg viewBox="0 0 400 300" className="absolute inset-0 size-full" preserveAspectRatio="none">
        <ellipse cx="80" cy="60" rx="38" ry="14" fill="#fff" opacity="0.9" />
        <ellipse cx="105" cy="52" rx="24" ry="13" fill="#fff" opacity="0.9" />
        <ellipse cx="315" cy="42" rx="30" ry="11" fill="#fff" opacity="0.85" />
        <path
          d="M-20 300 C 70 255, 110 200, 200 205 S 330 150, 430 95"
          stroke="#2b3352"
          strokeWidth="58"
          fill="none"
          strokeLinecap="round"
        />
        <path
          d="M-20 300 C 70 255, 110 200, 200 205 S 330 150, 430 95"
          stroke="#f2711c"
          strokeWidth="5"
          strokeDasharray="16 16"
          fill="none"
          strokeLinecap="round"
        />
      </svg>
      <div className="animate-drive absolute top-[38%] left-1/2 w-[42%] -translate-x-1/2 -translate-y-1/2 [&>svg]:size-full">
        <Logo disc={false} />
      </div>
      <FloatingSign kind="warning" className="top-[12%] left-[10%] w-[13%]" />
      <FloatingSign
        kind="no-entry"
        className="top-[18%] right-[11%] w-[11%] [animation-delay:-1.2s]"
      />
      <FloatingSign
        kind="parking"
        className="right-[16%] bottom-[10%] w-[11%] [animation-delay:-2.1s]"
      />
    </div>
  );
}
