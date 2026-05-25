/**
 * GrowthPlant — die Fortschritts-Pflanze des Design-Refresh.
 *
 * Wächst mit dem Bearbeitungsstand (0–100 %) in 5 deutlich unterscheidbaren
 * Stufen: gesät → Keimling → kräftig → fast ausgewachsen → in voller Blüte.
 * Geteiltes Motiv (Dashboard-Hero, Readiness-Auswertung, Onboarding, CTA).
 *
 * SVG-Pfade 1:1 aus dem abgestimmten Mockup qm/audits/mockups/pflanzenstufen.html.
 */

type Stage = 0 | 25 | 50 | 75 | 100;

/** Bearbeitungsstand (0–100) → Wachstumsstufe (Schwellen aus dem Mockup-Spec). */
export function plantStage(progress: number): Stage {
  const p = Math.max(0, Math.min(100, progress));
  if (p < 13) return 0;
  if (p < 38) return 25;
  if (p < 63) return 50;
  if (p < 88) return 75;
  return 100;
}

const POT = (
  <>
    <ellipse cx="60" cy="150" rx="40" ry="6" fill="#1A5276" opacity=".08" />
    <path d="M44 128 H76 L72 144 H48 Z" fill="#1A5276" />
    <path d="M42 122 H78 L76 130 H44 Z" fill="#E08A47" />
  </>
);

function StagePaths({ stage }: { stage: Stage }) {
  switch (stage) {
    case 0:
      return (
        <>
          {POT}
          <path d="M45 124 Q60 120 75 124" stroke="#6B4423" strokeWidth="3" fill="none" strokeLinecap="round" />
          <ellipse cx="60" cy="122" rx="3.6" ry="2.6" fill="#8B5A2B" />
        </>
      );
    case 25:
      return (
        <>
          {POT}
          <path d="M60 124 C60 116 60 110 60 104" stroke="#1E8449" strokeWidth="3.5" strokeLinecap="round" />
          <path d="M60 110 C52 108 48 102 49 97 C56 99 61 105 60 110Z" fill="#2ECC71" />
          <path d="M60 110 C68 108 72 102 71 97 C64 99 59 105 60 110Z" fill="#27AE60" />
        </>
      );
    case 50:
      return (
        <>
          {POT}
          <path d="M60 124 C60 104 60 92 60 82" stroke="#1E8449" strokeWidth="4" strokeLinecap="round" />
          <path d="M60 104 C48 100 43 88 46 79 C60 84 64 96 60 104Z" fill="#27AE60" />
          <path d="M60 96 C72 92 77 80 74 71 C60 76 56 88 60 96Z" fill="#2ECC71" />
          <path d="M60 86 C52 82 49 73 51 66 C60 70 64 80 60 86Z" fill="#1E8449" />
        </>
      );
    case 75:
      return (
        <>
          {POT}
          <path d="M60 124 C60 96 60 78 60 56" stroke="#1E8449" strokeWidth="4" strokeLinecap="round" />
          <path d="M60 104 C46 100 39 86 42 72 C58 78 64 92 60 104Z" fill="#27AE60" />
          <path d="M60 92 C76 86 84 70 80 56 C62 62 56 80 60 92Z" fill="#2ECC71" />
          <path d="M60 78 C48 73 42 60 45 48 C60 53 66 68 60 78Z" fill="#1E8449" />
          <path d="M60 66 C72 61 78 49 75 39 C62 44 56 58 60 66Z" fill="#27AE60" />
        </>
      );
    case 100:
      return (
        <>
          {POT}
          <path d="M60 124 C60 92 60 70 60 46" stroke="#1E8449" strokeWidth="4" strokeLinecap="round" />
          <path d="M60 106 C45 102 37 87 40 72 C57 78 64 92 60 106Z" fill="#27AE60" />
          <path d="M60 94 C77 88 85 71 81 56 C63 62 56 80 60 94Z" fill="#2ECC71" />
          <path d="M60 80 C48 75 42 62 45 50 C60 55 66 70 60 80Z" fill="#1E8449" />
          {/* Blüten */}
          <g transform="translate(60,40)" fill="#EC4899">
            <ellipse cx="0" cy="-8" rx="4" ry="6" />
            <ellipse cx="7.6" cy="-2.5" rx="4" ry="6" transform="rotate(72 7.6 -2.5)" />
            <ellipse cx="4.7" cy="6.5" rx="4" ry="6" transform="rotate(144 4.7 6.5)" />
            <ellipse cx="-4.7" cy="6.5" rx="4" ry="6" transform="rotate(216 -4.7 6.5)" />
            <ellipse cx="-7.6" cy="-2.5" rx="4" ry="6" transform="rotate(288 -7.6 -2.5)" />
          </g>
          <circle cx="60" cy="40" r="4.2" fill="#F4C20D" />
          <g transform="translate(40,62) scale(.8)" fill="#F472B6">
            <ellipse cx="0" cy="-8" rx="4" ry="6" />
            <ellipse cx="7.6" cy="-2.5" rx="4" ry="6" transform="rotate(72 7.6 -2.5)" />
            <ellipse cx="4.7" cy="6.5" rx="4" ry="6" transform="rotate(144 4.7 6.5)" />
            <ellipse cx="-4.7" cy="6.5" rx="4" ry="6" transform="rotate(216 -4.7 6.5)" />
            <ellipse cx="-7.6" cy="-2.5" rx="4" ry="6" transform="rotate(288 -7.6 -2.5)" />
          </g>
          <circle cx="40" cy="62" r="3.4" fill="#F4C20D" />
          <g transform="translate(80,58) scale(.72)" fill="#EC4899">
            <ellipse cx="0" cy="-8" rx="4" ry="6" />
            <ellipse cx="7.6" cy="-2.5" rx="4" ry="6" transform="rotate(72 7.6 -2.5)" />
            <ellipse cx="4.7" cy="6.5" rx="4" ry="6" transform="rotate(144 4.7 6.5)" />
            <ellipse cx="-4.7" cy="6.5" rx="4" ry="6" transform="rotate(216 -4.7 6.5)" />
            <ellipse cx="-7.6" cy="-2.5" rx="4" ry="6" transform="rotate(288 -7.6 -2.5)" />
          </g>
          <circle cx="80" cy="58" r="3" fill="#F4C20D" />
          {/* Funkeln (Belohnungs-Moment) */}
          <path className="qpr-sparkle" d="M30 34 l1.6 4 4 1.6 -4 1.6 -1.6 4 -1.6 -4 -4 -1.6 4 -1.6Z" fill="#F4C20D" />
          <path className="qpr-sparkle" d="M92 40 l1.2 3 3 1.2 -3 1.2 -1.2 3 -1.2 -3 -3 -1.2 3 -1.2Z" fill="#EC4899" style={{ animationDelay: ".7s" }} />
        </>
      );
  }
}

interface GrowthPlantProps {
  /** Bearbeitungsstand 0–100 (bestimmt die Wachstumsstufe). */
  progress: number;
  /** Höhe in px (Breite skaliert proportional 120:160). Default 160. */
  size?: number;
  className?: string;
  /** Leise wiegende Animation (z. B. im Auth-Screen). Default false. */
  sway?: boolean;
}

export function GrowthPlant({ progress, size = 160, className, sway = false }: GrowthPlantProps) {
  const stage = plantStage(progress);
  const width = Math.round((size * 120) / 160);
  return (
    <svg
      width={width}
      height={size}
      viewBox="0 0 120 160"
      fill="none"
      role="img"
      aria-label={`Fortschritts-Pflanze – Bearbeitungsstand ${Math.round(progress)} %`}
      className={[sway ? "qpr-sway" : "", className ?? ""].join(" ").trim() || undefined}
    >
      <StagePaths stage={stage} />
    </svg>
  );
}
