"use client";

/**
 * HeroScore — Compliance-Score-Donut + Inferenz-Metadaten + Branchen-Median-Bar.
 *
 * Konsumiert ComplianceScore aus /api/cockpit/atlas/score (siehe
 * apps/backend/app/schemas/cockpit_atlas.py). Wenn score_prozent null ist
 * (= noch nichts bewertbar), rendern wir explizit „Noch nicht bewertbar"
 * statt 0 % — sonst suggerieren wir Versagen wo eigentlich nur „kein Profil"
 * vorliegt.
 *
 * SVG-Donut 1:1 portiert aus apps/marketing/src/pages/mockups/dashboard.astro.
 */

import type { ComplianceScore } from "@/hooks/useAtlasPflichten";

interface Props {
  score: ComplianceScore | null;
  scoreError: string | null;
  /** Anzahl gematchter Pflichten (aus relevanten Pflichten ableitbar). */
  matched?: number;
  /** Anlassbezogene Pflichten. */
  anlass?: number;
  /** Pflichten mit Status 'klaerung-noetig'. */
  klaerung?: number;
}

const DONUT_R = 70;
const DONUT_CIRC = 2 * Math.PI * DONUT_R; // ~439.82

export function HeroScore({ score, scoreError, matched = 0, anlass = 0, klaerung = 0 }: Props) {
  const pct = score?.score_prozent ?? null;
  const offset = pct == null ? DONUT_CIRC : DONUT_CIRC * (1 - pct / 100);
  // Mock-Orientierungswert NIE anzeigen — ein erfundener Vergleich beschämt
  // Erstnutzer grundlos (R15/R16; Nicht-bauen-Liste: kein Benchmark ohne Daten).
  const median =
    score?.branchen_median_quelle === "mock" ? null : score?.branchen_median ?? null;

  const erfuellt = score?.erfuellte_pflichten ?? 0;
  const bewertbar = score?.bewertbare_pflichten ?? 0;

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <div className="text-[0.75rem] font-semibold tracking-wider uppercase text-cta mb-3">
        Compliance-Score
      </div>
      <div className="flex items-center gap-5">
        <svg viewBox="0 0 160 160" width="160" height="160" className="flex-none" role="img" aria-label={`Compliance-Score ${pct ?? 0} Prozent`}>
          <circle cx="80" cy="80" r={DONUT_R} fill="none" stroke="#E5E7EB" strokeWidth="14" />
          <circle
            cx="80"
            cy="80"
            r={DONUT_R}
            fill="none"
            stroke="#16A34A"
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={DONUT_CIRC}
            strokeDashoffset={offset}
            transform="rotate(-90 80 80)"
          />
          <text x="80" y="78" textAnchor="middle" className="fill-petrol-900" style={{ fontSize: 28, fontWeight: 700 }}>
            {pct == null ? "–" : `${pct}%`}
          </text>
          <text x="80" y="98" textAnchor="middle" className="fill-gray-400" style={{ fontSize: 11, fontWeight: 500, letterSpacing: "0.08em" }}>
            {pct == null ? "BEWERTBAR" : "ERFÜLLT"}
          </text>
        </svg>
        <div className="min-w-0 text-sm text-gray-700 leading-relaxed">
          {pct == null ? (
            <div className="text-gray-600">
              Noch keine bewertbaren Pflichten — bitte Profil vervollständigen.
            </div>
          ) : (
            <>
              <div>
                <strong className="text-green-600 text-base">{erfuellt}</strong>
                <span className="text-gray-500">/{bewertbar}</span> Pflichten erfüllt
              </div>
              <div className="text-xs text-gray-400 mt-1">
                {matched} gematcht · {anlass} anlassbezogen · {klaerung} Klärung
              </div>
            </>
          )}
          {scoreError && (
            <div className="text-xs text-red-600 mt-2">{scoreError}</div>
          )}
        </div>
      </div>

      {/* Branchen-Median-Bar (nur wenn pct vorhanden) */}
      {pct != null && median != null && (
        <div className="mt-5 pt-4 border-t border-gray-100">
          <div className="flex items-center justify-between text-xs text-gray-500 mb-1.5">
            <span>Branchen-Median</span>
            <span className="font-semibold text-gray-700">{median}%</span>
          </div>
          <div className="relative h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="absolute top-0 left-0 h-full bg-gray-300 rounded-full"
              style={{ width: `${median}%` }}
            />
            <div
              className="absolute top-0 h-full w-0.5 bg-petrol-700"
              style={{ left: `${pct}%` }}
              aria-label={`Sie: ${pct}%`}
            />
          </div>
        </div>
      )}
    </div>
  );
}
