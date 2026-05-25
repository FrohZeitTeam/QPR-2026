/**
 * ProgressRing — kreisförmiger Bearbeitungsstand-Ring (Design-Refresh).
 *
 * Petrol→Grün-Verlauf, abgerundete Enden; Mitte zeigt Prozent + Label.
 * Genutzt im Dashboard-Hero (#109); bewusst rein präsentational.
 */

interface ProgressRingProps {
  /** 0–100 */
  percent: number;
  size?: number;
  /** Strichstärke */
  stroke?: number;
  label?: string;
  className?: string;
}

export function ProgressRing({
  percent,
  size = 160,
  stroke = 15,
  label = "Bearbeitungsstand",
  className,
}: ProgressRingProps) {
  const p = Math.max(0, Math.min(100, percent));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const filled = (p / 100) * c;
  const gid = `pr-grad-${size}-${stroke}`;

  return (
    <div className={`relative ${className ?? ""}`} style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#eef2f7" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={`url(#${gid})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={`${filled} ${c}`}
          style={{ transition: "stroke-dasharray 600ms ease" }}
        />
        <defs>
          <linearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#2471A3" />
            <stop offset="1" stopColor="#27AE60" />
          </linearGradient>
        </defs>
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-[2.2rem] font-extrabold leading-none text-petrol-600 tabular-nums">{Math.round(p)}%</span>
        {label && (
          <small className="mt-1 text-[0.58rem] font-semibold uppercase tracking-wide text-gray-500">{label}</small>
        )}
      </div>
    </div>
  );
}
