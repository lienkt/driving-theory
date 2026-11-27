import type { SignCatalogue } from "~/lib/api-types";

type Kind = SignCatalogue["categories"][number]["kind"];

/** Each category's colours: the card's soft background and its accent edge. */
export const KIND_STYLE: Record<Kind, { tint: string; edge: string }> = {
  danger: { tint: "bg-[#fff0f1]", edge: "border-l-[#e53950]" },
  priority: { tint: "bg-[#fff8e0]", edge: "border-l-[#f2b600]" },
  prohibition: { tint: "bg-[#fff0f1]", edge: "border-l-[#e53950]" },
  mandatory: { tint: "bg-sign-blue-tint", edge: "border-l-sign-blue" },
  stopping_parking: { tint: "bg-sign-blue-tint", edge: "border-l-[#e53950]" },
  information: { tint: "bg-sign-blue-tint", edge: "border-l-sign-blue" },
  special_rules: { tint: "bg-sign-blue-tint", edge: "border-l-sign-blue" },
  zonal: { tint: "bg-chip", edge: "border-l-ink" },
  supplementary_panel: { tint: "bg-chip", edge: "border-l-ink" },
  panel_symbol: { tint: "bg-chip", edge: "border-l-ink" },
  information_symbol: { tint: "bg-sign-blue-tint", edge: "border-l-sign-blue" },
  vehicle_sign: { tint: "bg-accent-tint", edge: "border-l-accent" },
  traffic_light: { tint: "bg-[#eaf7ef]", edge: "border-l-go" },
  road_marking: { tint: "bg-chip", edge: "border-l-ink" },
};

/**
 * A drawing of what the category's signs look like: a red-edged triangle for danger signs,
 * a yellow diamond for priority, a red ring for prohibitions, and so on. Decorative.
 */
export function SignCategoryEmblem({ kind, code }: { kind: Kind; code: string }) {
  const red = "#e53950";
  const blue = "#2546d4";
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className="size-full drop-shadow-sm">
      {kind === "danger" && (
        <>
          <path
            d="M24 5 44 41H4Z"
            fill="#fff"
            stroke={red}
            strokeWidth="5"
            strokeLinejoin="round"
          />
          <path d="M24 18v10" stroke="#141a33" strokeWidth="3.5" strokeLinecap="round" />
          <circle cx="24" cy="34" r="2.2" fill="#141a33" />
        </>
      )}
      {kind === "priority" && (
        <>
          <rect
            x="9"
            y="9"
            width="30"
            height="30"
            rx="3"
            transform="rotate(45 24 24)"
            fill="#fff"
            stroke="#141a33"
            strokeWidth="1"
          />
          <rect
            x="14"
            y="14"
            width="20"
            height="20"
            rx="2"
            transform="rotate(45 24 24)"
            fill="#f2c200"
          />
        </>
      )}
      {kind === "prohibition" && (
        <circle cx="24" cy="24" r="17" fill="#fff" stroke={red} strokeWidth="6" />
      )}
      {kind === "mandatory" && (
        <>
          <circle cx="24" cy="24" r="20" fill={blue} />
          <path
            d="M24 34V15M16.5 22 24 14.5 31.5 22"
            fill="none"
            stroke="#fff"
            strokeWidth="4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </>
      )}
      {kind === "stopping_parking" && (
        <>
          <circle cx="24" cy="24" r="17" fill={blue} stroke={red} strokeWidth="6" />
          <path d="M12.5 12.5 35.5 35.5" stroke={red} strokeWidth="6" />
        </>
      )}
      {(kind === "information" || kind === "information_symbol") && (
        <>
          <rect x="5" y="5" width="38" height="38" rx="7" fill={blue} />
          <circle cx="24" cy="15" r="3" fill="#fff" />
          <path d="M24 22v14" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
        </>
      )}
      {kind === "special_rules" && (
        <>
          <rect x="5" y="8" width="38" height="32" rx="6" fill={blue} />
          <rect x="11" y="14" width="26" height="20" rx="3" fill="#fff" />
          <path d="M16 29h16" stroke={blue} strokeWidth="3" strokeLinecap="round" />
        </>
      )}
      {kind === "zonal" && (
        <>
          <rect
            x="4"
            y="9"
            width="40"
            height="30"
            rx="5"
            fill="#fff"
            stroke="#141a33"
            strokeWidth="2"
          />
          <text
            x="24"
            y="30"
            textAnchor="middle"
            fontFamily="Overpass, Arial, sans-serif"
            fontWeight="900"
            fontSize="12"
            fill="#141a33"
          >
            ZONE
          </text>
        </>
      )}
      {(kind === "supplementary_panel" || kind === "panel_symbol" || kind === "road_marking") && (
        <>
          <rect
            x="6"
            y="13"
            width="36"
            height="22"
            rx="4"
            fill="#fff"
            stroke="#141a33"
            strokeWidth="2.5"
          />
          <text
            x="24"
            y="29"
            textAnchor="middle"
            fontFamily="Overpass, Arial, sans-serif"
            fontWeight="900"
            fontSize="12"
            fill="#141a33"
          >
            {code}
          </text>
        </>
      )}
      {kind === "vehicle_sign" && (
        <>
          <rect x="6" y="11" width="36" height="26" rx="5" fill="#f2711c" />
          <rect
            x="10"
            y="15"
            width="28"
            height="18"
            rx="3"
            fill="none"
            stroke="#fff"
            strokeWidth="2"
          />
          <text
            x="24"
            y="29"
            textAnchor="middle"
            fontFamily="Overpass, Arial, sans-serif"
            fontWeight="900"
            fontSize="12"
            fill="#fff"
          >
            {code}
          </text>
        </>
      )}
      {kind === "traffic_light" && (
        <>
          <rect x="15" y="4" width="18" height="40" rx="6" fill="#141a33" />
          <circle cx="24" cy="13" r="4" fill={red} />
          <circle cx="24" cy="24" r="4" fill="#f2c200" />
          <circle cx="24" cy="35" r="4" fill="#1d9d4a" />
        </>
      )}
    </svg>
  );
}
