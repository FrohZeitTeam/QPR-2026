"use client";

import type { GapItem, AnswerStatus } from "@/lib/types";

// ─── Status label helper ──────────────────────────────────────────────────────

const STATUS_LABELS: Record<AnswerStatus, { label: string; cls: string }> = {
  erfuellt: { label: "Erfüllt", cls: "bg-green-100 text-green-800" },
  teilweise: { label: "Teilweise", cls: "bg-yellow-100 text-yellow-800" },
  offen: { label: "Offen", cls: "bg-red-100 text-red-800" },
  nicht_zutreffend: { label: "N.z.", cls: "bg-gray-100 text-gray-600" },
};

// ─── QB label map ─────────────────────────────────────────────────────────────

const QB_LABELS: Record<string, string> = {
  QB1: "QB 1 – Unterstützung bei der Mobilität",
  QB2: "QB 2 – Kognitiv / kommunikative Fähigkeiten",
  QB3: "QB 3 – Verhaltensauffälligkeiten",
  QB4: "QB 4 – Selbstversorgung",
  QB5: "QB 5 – Behandlungspflege",
};

// ─── Props ────────────────────────────────────────────────────────────────────

interface GapListProps {
  gapsByQb: Record<string, GapItem[]>;
  totalGaps: number;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function GapList({ gapsByQb, totalGaps }: GapListProps) {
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
        const qbLabel = QB_LABELS[qbKey] ?? qbKey;

        return (
          <section key={qbKey}>
            <div className="flex items-center gap-3 mb-3">
              <h3 className="text-sm font-bold text-gray-800">{qbLabel}</h3>
              <span className="text-xs bg-red-100 text-red-700 font-medium px-2 py-0.5 rounded-full">
                {items.length} {items.length === 1 ? "Lücke" : "Lücken"}
              </span>
            </div>
            <div className="space-y-2">
              {items.map((gap) => {
                const statusCfg =
                  STATUS_LABELS[gap.status as AnswerStatus] ?? STATUS_LABELS.offen;
                return (
                  <div
                    key={gap.item_id}
                    className="bg-white border border-gray-200 rounded-lg p-3"
                  >
                    <div className="flex items-start gap-3">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs font-mono text-gray-400">
                            {gap.item_code}
                          </span>
                          <span className="text-xs text-gray-500">
                            {gap.aspect_title}
                          </span>
                        </div>
                        <p className="text-sm text-gray-800 leading-snug">
                          {gap.text}
                        </p>
                        {gap.evidence_hint && (
                          <div className="mt-2 bg-amber-50 border border-amber-100 rounded px-2.5 py-1.5">
                            <p className="text-xs font-semibold text-amber-700 mb-0.5">
                              Fehlende Nachweise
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
                        className={`shrink-0 text-xs font-medium px-2 py-0.5 rounded ${statusCfg.cls}`}
                      >
                        {statusCfg.label}
                      </span>
                    </div>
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
