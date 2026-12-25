interface LogoProps {
  size?: number;
  gold?: boolean;
  className?: string;
}

/**
 * SeatLogic custom geometric mark:
 * Three tiered admission seat/graph nodes linked by an upward-only upgrade path,
 * representing JoSAA's upward allocation logic & verified rule connections.
 */
export function Logo({ size = 26, gold = false, className = "" }: LogoProps) {
  const accent = gold ? "#d4af37" : "currentColor";

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Architectural frame */}
      <rect
        x="2"
        y="2"
        width="28"
        height="28"
        rx="8"
        stroke={accent}
        strokeWidth="1.6"
        strokeOpacity="0.9"
      />
      {/* Upward-only upgrade path */}
      <path
        d="M9.5 22L16 15.5L22.5 9.5"
        stroke={accent}
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Subtle cross-branch seat link */}
      <path
        d="M16 15.5H22"
        stroke={accent}
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeOpacity="0.45"
      />
      {/* Tiered seat nodes */}
      <circle cx="9.5" cy="22" r="2.4" fill={accent} fillOpacity="0.5" />
      <circle cx="16" cy="15.5" r="2.4" fill={accent} fillOpacity="0.78" />
      <circle cx="22.5" cy="9.5" r="2.9" fill={accent} />
      <circle cx="22" cy="15.5" r="1.5" fill={accent} fillOpacity="0.45" />
    </svg>
  );
}
