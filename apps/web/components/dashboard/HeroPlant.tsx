"use client";

/**
 * HeroPlant — die Wachstums-Karte des Lage-Dashboards.
 *
 * Seit R16 eine kleine Landschafts-Szene (Marken-Motiv aus Login/Landing):
 * Himmel-Verlauf, kleine Sonne, Hügel als Bodenlinie, Pflanze wächst mit dem
 * Score. Die Stage-Pill sitzt in der Kopfzeile statt als absolutes Overlay
 * (überdeckte mobil die Caption — R16-Design D7-2).
 */

import { GrowthPlant } from "@/components/illustrations/GrowthPlant";

interface Props {
  pct: number | null;
  /** Optionaler Subtext, z. B. „in 30 Tagen vor MD-Prüfung". */
  subtitle?: string;
}

function plantStage(pct: number): number {
  if (pct >= 100) return 100;
  if (pct >= 75) return 75;
  if (pct >= 50) return 50;
  if (pct >= 25) return 25;
  return 0;
}

function captionFor(pct: number, stage: number): string {
  if (stage === 100) return `Bei ${pct}% — in voller Blüte`;
  if (stage >= 75) return `Bei ${pct}% — fast in voller Blüte`;
  if (stage >= 50) return `Bei ${pct}% — wächst kräftig`;
  if (stage >= 25) return `Bei ${pct}% — erste Triebe`;
  return `Bei ${pct}% — frisch gesät`;
}

export function HeroPlant({ pct, subtitle }: Props) {
  const safePct = pct ?? 0;
  const stage = plantStage(safePct);
  const stageLabel = `Wachstumsstufe ${stage === 0 ? 1 : stage / 25 + 1}/5`;

  return (
    <div
      className="relative overflow-hidden rounded-xl border border-gray-200 shadow-sm p-6"
      style={{ background: "linear-gradient(180deg, #DCEFF8 0%, #EAF6FB 55%, #F4FAF4 100%)" }}
    >
      <div className="relative z-10 flex items-center justify-between gap-2 mb-3">
        <div className="text-[0.75rem] font-semibold tracking-wider uppercase text-cta">
          Ihr Wachstum
        </div>
        <span className="rounded-full border border-petrol-200 bg-white/80 px-2.5 py-1 text-[0.6875rem] font-semibold text-petrol-900 shadow-sm">
          🌱 {stageLabel}
        </span>
      </div>

      {/* Kleine Sonne oben rechts */}
      <div
        aria-hidden
        className="absolute right-6 top-10 h-9 w-9 rounded-full"
        style={{
          background:
            "radial-gradient(circle at 50% 50%, #FFF6D6 0%, #FFE08A 55%, #FCD34D 100%)",
          boxShadow: "0 0 28px 10px rgba(252,211,77,.45)",
        }}
      />

      <div className="relative z-10 flex flex-col items-center gap-3">
        <GrowthPlant progress={safePct} size={210} sway />
        <div className="text-center max-w-xs pb-4">
          <div className="text-base font-bold text-petrol-900 leading-tight">
            {pct == null ? "Noch nicht bewertbar" : captionFor(safePct, stage)}
          </div>
          {subtitle && (
            <div className="text-xs text-petrol-700/75 mt-1 leading-relaxed">{subtitle}</div>
          )}
        </div>
      </div>

      {/* Hügel als Bodenlinie (Marken-Motiv aus Login/Landing) */}
      <svg
        aria-hidden
        className="pointer-events-none absolute inset-x-0 bottom-0"
        viewBox="0 0 400 56"
        preserveAspectRatio="none"
        style={{ height: 56, width: "100%" }}
      >
        <path
          d="M0 34 C 70 12 130 44 200 30 C 270 18 330 40 400 26 L400 56 L0 56 Z"
          fill="#7FB069"
          opacity="0.85"
        />
        <path
          d="M0 44 C 90 26 180 52 260 40 C 320 32 370 46 400 38 L400 56 L0 56 Z"
          fill="#5C9E54"
        />
      </svg>
    </div>
  );
}
