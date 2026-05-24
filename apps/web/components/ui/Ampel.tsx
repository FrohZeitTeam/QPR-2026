"use client";

import type { AmpelValue } from "@/lib/types";

// ─── Config ───────────────────────────────────────────────────────────────────

const AMPEL_CONFIG: Record<
  AmpelValue,
  { label: string; bgClass: string; textClass: string; dotClass: string }
> = {
  // dotClass nutzt die WCAG-AA-konformen Ampel-Token (globals.css), nicht mehr
  // die alten, zu hellen Hex-Werte (#C6892A 2.99:1 / #2E8B57 4.25:1 → R5-3-B).
  gruen: {
    label: "Gut",
    bgClass: "bg-green-100",
    textClass: "text-green-800",
    dotClass: "bg-ampel-gruen",
  },
  gelb: {
    label: "Verbesserungsbedarf",
    bgClass: "bg-yellow-100",
    textClass: "text-yellow-800",
    dotClass: "bg-ampel-gelb",
  },
  rot: {
    label: "Handlungsbedarf",
    bgClass: "bg-red-100",
    textClass: "text-red-800",
    dotClass: "bg-ampel-rot",
  },
  "n/a": {
    label: "Nicht bewertet",
    bgClass: "bg-gray-100",
    textClass: "text-gray-600",
    dotClass: "bg-gray-400",
  },
};

// ─── Props ────────────────────────────────────────────────────────────────────

interface AmpelBadgeProps {
  /** Ampel status value from the API */
  value: AmpelValue;
  /** Optional score as returned by the API (float 0–1). Displayed as percentage. */
  score?: number | null;
  /** Badge size variant */
  size?: "sm" | "md" | "lg";
  /** Show the text label alongside the dot */
  showLabel?: boolean;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function AmpelBadge({
  value,
  score,
  size = "md",
  showLabel = true,
}: AmpelBadgeProps) {
  const cfg = AMPEL_CONFIG[value] ?? AMPEL_CONFIG["n/a"];

  const dotSize =
    size === "sm" ? "w-2.5 h-2.5" : size === "lg" ? "w-4 h-4" : "w-3 h-3";

  const textSize =
    size === "sm" ? "text-xs" : size === "lg" ? "text-base font-semibold" : "text-sm";

  const padding =
    size === "sm" ? "px-2 py-0.5" : size === "lg" ? "px-3 py-1.5" : "px-2.5 py-1";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-medium ${padding} ${cfg.bgClass} ${cfg.textClass} ${textSize}`}
    >
      <span className={`rounded-full flex-shrink-0 ${dotSize} ${cfg.dotClass}`} />
      {showLabel && <span>{cfg.label}</span>}
      {score !== null && score !== undefined && (
        <span className="ml-0.5 tabular-nums">{Math.round(score * 100)}&nbsp;%</span>
      )}
    </span>
  );
}

// ─── Large score display (for dashboard) ─────────────────────────────────────

interface AmpelScoreProps {
  value: AmpelValue;
  /** Score as returned by the API (float 0–1). Displayed as percentage. */
  score: number | null;
  label?: string;
}

export function AmpelScore({ value, score, label }: AmpelScoreProps) {
  const cfg = AMPEL_CONFIG[value] ?? AMPEL_CONFIG["n/a"];

  const borderColor =
    value === "gruen"
      ? "border-ampel-gruen"
      : value === "gelb"
      ? "border-ampel-gelb"
      : value === "rot"
      ? "border-ampel-rot"
      : "border-gray-300";

  // Score-Zahl ist Text auf Weiß → WCAG-AA-Token statt der alten Hex-Werte.
  const scoreColor =
    value === "gruen"
      ? "text-ampel-gruen"
      : value === "gelb"
      ? "text-ampel-gelb"
      : value === "rot"
      ? "text-ampel-rot"
      : "text-gray-500";

  return (
    <div className="flex flex-col items-center gap-2">
      <div
        className={`w-24 h-24 rounded-full border-4 ${borderColor} flex items-center justify-center ${cfg.bgClass}`}
      >
        <span className={`text-2xl font-bold tabular-nums ${scoreColor}`}>
          {score !== null && score !== undefined ? `${Math.round(score * 100)}%` : "–"}
        </span>
      </div>
      {label && (
        <span className={`text-sm font-medium ${cfg.textClass}`}>{label}</span>
      )}
      <AmpelBadge value={value} size="sm" showLabel score={null} />
    </div>
  );
}
