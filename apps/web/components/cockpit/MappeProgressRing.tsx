"use client";

/**
 * MappeProgressRing — SVG-Fortschrittsring (stroke-dasharray).
 *
 * Reine Praesentations-Komponente: keine Datenladung, kein State. Wird
 * sowohl in der Top-Bar als auch potentiell in Listen/Snapshots wieder-
 * verwendet, daher als eigenstaendige Datei.
 */

interface MappeProgressRingProps {
  /** Wert 0..1 — wird auf [0, 1] geclampt. */
  value: number;
  size?: number;
  stroke?: number;
  /** Label-Override (sonst Prozentzahl). */
  label?: string;
}

export function MappeProgressRing({
  value,
  size = 64,
  stroke = 6,
  label,
}: MappeProgressRingProps) {
  const clamped = Math.max(0, Math.min(1, value));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const dash = circumference * clamped;
  const percent = Math.round(clamped * 100);
  const text = label ?? `${percent}%`;
  const cx = size / 2;
  const cy = size / 2;

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label={`Fortschritt ${percent} Prozent`}
    >
      <circle
        cx={cx}
        cy={cy}
        r={radius}
        fill="none"
        stroke="#E8F4F6"
        strokeWidth={stroke}
      />
      <circle
        cx={cx}
        cy={cy}
        r={radius}
        fill="none"
        stroke="#1A5276"
        strokeWidth={stroke}
        strokeLinecap="round"
        strokeDasharray={`${dash} ${circumference}`}
        transform={`rotate(-90 ${cx} ${cy})`}
      />
      <text
        x={cx}
        y={cy + 4}
        textAnchor="middle"
        fontSize={size <= 48 ? 11 : 13}
        fontWeight={700}
        fill="#154360"
        fontFamily="Inter, sans-serif"
      >
        {text}
      </text>
    </svg>
  );
}
