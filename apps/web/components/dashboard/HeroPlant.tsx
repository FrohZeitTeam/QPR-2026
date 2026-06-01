"use client";

/**
 * HeroPlant — Wrapper um GrowthPlant mit Petrol-Gradient-Background +
 * Caption „Bei X%". Pflanze schwingt; Stage wird ueber plantStage() aus
 * score_prozent abgeleitet.
 */

import { GrowthPlant, plantStage } from "@/components/illustrations/GrowthPlant";

interface Props {
  pct: number | null;
  /** Optionaler Subtext, z. B. „in 30 Tagen vor MD-Pruefung". */
  subtitle?: string;
}

function captionFor(pct: number, stage: number): string {
  if (stage === 100) return `Bei ${pct}% — in voller Bluete`;
  if (stage >= 75) return `Bei ${pct}% — fast in voller Bluete`;
  if (stage >= 50) return `Bei ${pct}% — waechst kraeftig`;
  if (stage >= 25) return `Bei ${pct}% — erste Triebe`;
  return `Bei ${pct}% — frisch gesaet`;
}

export function HeroPlant({ pct, subtitle }: Props) {
  const safePct = pct ?? 0;
  const stage = plantStage(safePct);
  const stageLabel = `Wachstumsstufe ${stage === 0 ? 1 : stage / 25 + 1}/5`;

  return (
    <div
      className="relative overflow-hidden rounded-xl border border-gray-200 shadow-sm p-6"
      style={{ background: "linear-gradient(135deg, #E8F4F6 0%, #C5E8EB 100%)" }}
    >
      <div className="text-[0.75rem] font-semibold tracking-wider uppercase text-cta mb-3">
        Ihr Wachstum
      </div>
      <div className="flex flex-col items-center gap-3 relative">
        <GrowthPlant progress={safePct} size={200} sway />
        <div className="text-center max-w-xs">
          <div className="text-base font-bold text-petrol-900 leading-tight">
            {pct == null ? "Noch nicht bewertbar" : captionFor(safePct, stage)}
          </div>
          {subtitle && (
            <div className="text-xs text-petrol-700/75 mt-1 leading-relaxed">{subtitle}</div>
          )}
        </div>
        <div className="absolute -bottom-2 -right-2 rounded-full border border-petrol-200 bg-white/75 px-2.5 py-1 text-[0.6875rem] font-semibold text-petrol-900 shadow-sm backdrop-blur">
          🌱 {stageLabel}
        </div>
      </div>
    </div>
  );
}
