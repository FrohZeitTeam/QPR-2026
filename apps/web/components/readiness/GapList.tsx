"use client";

import type { GapItem } from "@/lib/types";
import { qbLabel, statusTone, TONE_CHIP_CLASS } from "@/lib/qb-labels";
import { GapTemplateActions } from "./GapTemplateActions";
import { KiActionsPanel } from "./KiActionsPanel";

// ─── Status label helper ──────────────────────────────────────────────────────

/** Lesbares Label je rohem Status (typ-bewusst). */
function gapStatusLabel(status: string): string {
  const map: Record<string, string> = {
    A: "A – erfüllt",
    B: "B – Hinweis",
    C: "C – Handlungsbedarf",
    D: "D – negative Folgen",
    ja: "Ja",
    nein: "Nein",
    tnz: "trifft nicht zu",
    entfaellt: "entfällt",
    offen: "Offen",
    erfuellt: "Erfüllt",
    teilweise: "Teilweise",
    nicht_zutreffend: "N.z.",
  };
  return map[status] ?? status;
}

/** B ist ein Hinweis, kein Blocker — wird visuell abgesetzt dargestellt. */
function isHint(status: string): boolean {
  return status === "B" || status === "teilweise";
}

// ─── Props ────────────────────────────────────────────────────────────────────

interface GapListProps {
  gapsByQb: Record<string, GapItem[]>;
  totalGaps: number;
  assessmentId: number;
  /**
   * Referenz (public_token oder numerische id) für API-Calls — bei
   * fehlender Angabe wird ``assessmentId`` als Fallback verwendet.
   */
  assessmentRef?: string;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function GapList({ gapsByQb, totalGaps, assessmentId, assessmentRef }: GapListProps) {
  const apiRef = assessmentRef ?? String(assessmentId);
  const qbEntries = Object.entries(gapsByQb).sort(([a], [b]) =>
    a.localeCompare(b)
  );

  if (totalGaps === 0) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-3">
          <svg className="w-6 h-6 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <p className="text-gray-700 font-semibold">Keine offenen Lücken</p>
        <p className="text-gray-500 text-sm mt-1">
          Alle beantworteten Prüfpunkte sind als erfüllt markiert.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {qbEntries.map(([qbKey, items]) => {
        if (items.length === 0) return null;
        const qbLabelText = qbLabel(qbKey);
        const blockerCount = items.filter((g) => !isHint(g.status)).length;
        const hintCount = items.length - blockerCount;

        return (
          <section key={qbKey}>
            <div className="flex items-center gap-2 mb-3 flex-wrap">
              <h3 className="text-sm font-bold text-gray-800">{qbLabelText}</h3>
              {blockerCount > 0 && (
                <span className="text-xs bg-red-100 text-red-700 font-medium px-2 py-0.5 rounded-full">
                  {blockerCount} {blockerCount === 1 ? "Handlungsbedarf" : "Handlungsbedarfe"}
                </span>
              )}
              {hintCount > 0 && (
                <span className="text-xs bg-yellow-100 text-yellow-800 font-medium px-2 py-0.5 rounded-full">
                  {hintCount} {hintCount === 1 ? "Hinweis" : "Hinweise"}
                </span>
              )}
            </div>
            <div className="space-y-2">
              {items.map((gap) => {
                const hint = isHint(gap.status);
                const tone = statusTone(gap.status);
                return (
                  <div
                    key={gap.item_id}
                    className={`border rounded-lg p-3 ${
                      hint ? "bg-yellow-50/50 border-yellow-200" : "bg-white border-gray-200"
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1 flex-wrap">
                          <span className="text-xs font-mono text-gray-400">
                            {gap.item_code}
                          </span>
                          <span className="text-xs text-gray-500">
                            {gap.aspect_title}
                          </span>
                          {gap.negative_folgen && (
                            <span className="text-[11px] font-semibold px-1.5 py-0.5 rounded bg-red-100 text-red-800">
                              negative Folgen
                            </span>
                          )}
                        </div>
                        <p className="text-sm text-gray-800 leading-snug">
                          {gap.text}
                        </p>
                        {gap.evidence_hint && (
                          <div className="mt-2 bg-amber-50 border border-amber-100 rounded px-2.5 py-1.5">
                            <p className="text-xs font-semibold text-amber-700 mb-0.5">
                              {hint ? "Hinweis/Beleg" : "Fehlende Nachweise"}
                            </p>
                            <p className="text-xs text-amber-800 leading-relaxed">
                              {gap.evidence_hint}
                            </p>
                          </div>
                        )}
                        {gap.note && (
                          <p className="mt-1.5 text-xs text-gray-500 italic">
                            Notiz: {gap.note}
                          </p>
                        )}
                      </div>
                      <span
                        className={`shrink-0 text-xs font-medium px-2 py-0.5 rounded ${TONE_CHIP_CLASS[tone]}`}
                      >
                        {gapStatusLabel(gap.status)}
                      </span>
                    </div>

                    {/* Passenden Entwurf für genau diese Frage erzeugen */}
                    <GapTemplateActions
                      qbKey={qbKey}
                      itemCode={gap.item_code}
                      assessmentId={assessmentId}
                      answerId={gap.answer_id}
                    />

                    {/* KI-Maßnahmen je Lücke (Issue #228) — On-Demand-Laden. */}
                    <KiActionsPanel
                      assessmentRef={apiRef}
                      gapId={gap.item_code}
                    />
                  </div>
                );
              })}
            </div>
          </section>
        );
      })}
    </div>
  );
}
