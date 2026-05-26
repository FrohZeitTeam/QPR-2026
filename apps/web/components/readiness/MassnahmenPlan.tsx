"use client";

/**
 * MassnahmenPlan — die abgeleitete Auswertung der Bestandsaufnahme: Gesamt-Ampel,
 * Stärken (was schon gut läuft) und priorisierte Maßnahmen (was als Nächstes hilft).
 *
 * Das System leitet das aus den Antworten ab (kein Selbst-Benoten). Die konkreten
 * Ein-Klick-Aktionen (Vorlage erstellen) liegen direkt an den Items im IntakeBlock;
 * hier ist die Übersicht + Priorisierung.
 */

import { GrowthPlant } from "@/components/illustrations/GrowthPlant";
import { AMPEL_UI, type IntakePlan } from "@/lib/intake";
import { qbFriendly } from "@/lib/qb-labels";

const PRIO_UI: Record<number, { label: string; cls: string }> = {
  0: { label: "Dringend", cls: "bg-rose-100 text-rose-800" },
  1: { label: "Offen", cls: "bg-rose-50 text-rose-700" },
  2: { label: "Im Aufbau", cls: "bg-amber-50 text-amber-800" },
};

interface MassnahmenPlanProps {
  plan: IntakePlan;
  pruefteil: "1a" | "1b";
  /** Optional: zum Item springen (wechselt erst den QB, dann scrollt). */
  onJump?: (qbKey: string, itemCode: string) => void;
}

export function MassnahmenPlan({ plan, pruefteil, onJump }: MassnahmenPlanProps) {
  const overall = AMPEL_UI[plan.overall_ampel] ?? AMPEL_UI.grau;
  const answeredPct =
    plan.total_questions > 0
      ? Math.round((plan.answered_questions / plan.total_questions) * 100)
      : 0;

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 space-y-4">
      {/* Kopf: Gesamt-Stand */}
      <div className="flex items-center gap-3">
        <span className={`w-3 h-3 rounded-full ${overall.dot}`} aria-hidden />
        <div className="flex-1 min-w-0">
          <h2 className="text-base font-bold text-gray-900">Ihre Auswertung</h2>
          <p className="text-xs text-gray-500">
            {plan.answered_questions} von {plan.total_questions} Fragen beantwortet ({answeredPct}%)
            {" · "}aus Ihren Angaben abgeleitet, keine Note
          </p>
        </div>
      </div>

      {/* QB-Ampeln */}
      {Object.keys(plan.qb_ampeln).length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(plan.qb_ampeln)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([qb, ampel]) => {
              const ui = AMPEL_UI[ampel] ?? AMPEL_UI.grau;
              return (
                <span
                  key={qb}
                  className={`inline-flex items-center gap-1.5 text-xs px-2 py-1 rounded-lg border bg-white ${ui.ring}`}
                  title={ui.label}
                >
                  <span className={`w-2 h-2 rounded-full ${ui.dot}`} aria-hidden />
                  <span className="font-medium text-gray-700">{qb}</span>
                  <span className="text-gray-400 hidden sm:inline truncate max-w-[10rem]">
                    {qbFriendly(qb, pruefteil)}
                  </span>
                </span>
              );
            })}
        </div>
      )}

      {/* Stärken */}
      {plan.staerken.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-green-800 uppercase tracking-wide mb-1.5 flex items-center gap-1.5">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
            Das läuft schon gut ({plan.staerken.length})
          </h3>
          <ul className="space-y-1">
            {plan.staerken.map((s) => (
              <li key={s.item_code} className="text-xs text-green-800 bg-green-50 border border-green-200 rounded px-2 py-1">
                <span className="font-mono text-[10px] text-green-600 mr-1.5">{s.item_code}</span>
                {s.text}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Maßnahmen */}
      <div>
        <h3 className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-2">
          Nächste Schritte ({plan.massnahmen.length})
        </h3>
        {plan.massnahmen.length === 0 ? (
          <p className="text-sm text-gray-500">
            Aktuell kein Handlungsbedarf abgeleitet. Beantworten Sie weitere Fragen, um
            Ihre Auswertung zu vervollständigen.
          </p>
        ) : (
          <ol className="space-y-2">
            {plan.massnahmen.map((m, i) => {
              const prio = PRIO_UI[m.prioritaet] ?? PRIO_UI[1];
              const dokActions = m.actions.filter((a) => a.action_kind === "dokument");
              const otherActions = m.actions.filter((a) => a.action_kind !== "dokument");
              return (
                <li key={`${m.item_code}-${i}`}>
                  <a
                    href={`#intake-item-${m.item_code}`}
                    onClick={
                      onJump
                        ? (e) => {
                            e.preventDefault();
                            onJump(m.qb_key, m.item_code);
                          }
                        : undefined
                    }
                    className="flex items-start gap-2 rounded-lg border border-gray-200 px-3 py-2.5 hover:border-petrol-300 hover:bg-petrol-50/40 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
                  >
                    <span className={`shrink-0 text-[10px] font-semibold px-1.5 py-0.5 rounded ${prio.cls}`}>
                      {prio.label}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-gray-800 leading-snug">{m.text}</p>
                      <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 mt-1 text-[11px] text-gray-400">
                        <span className="font-mono">{m.item_code}</span>
                        <span>·</span>
                        <span>{qbFriendly(m.qb_key, pruefteil)}</span>
                      </div>
                      {otherActions.length > 0 && (
                        <ul className="mt-1.5 space-y-0.5">
                          {otherActions.map((a, j) => (
                            <li key={j} className="text-xs text-petrol-700 flex items-center gap-1">
                              <svg className="w-3 h-3 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                              </svg>
                              {a.action_kind === "nachweis" ? `Nachweis: ${a.target}` : a.target}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                    <span className="shrink-0 self-center text-petrol-400" aria-hidden>
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                      </svg>
                    </span>
                  </a>
                  {/* Issue #33: „Vorlage erstellen" als echter Button (nicht Inline-Text/Anchor) */}
                  {dokActions.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1.5 px-1">
                      {dokActions.map((a, j) => (
                        <button
                          key={j}
                          type="button"
                          onClick={
                            onJump
                              ? () => onJump(m.qb_key, m.item_code)
                              : undefined
                          }
                          className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1.5 rounded-lg border border-petrol-600 text-petrol-700 bg-petrol-50 hover:bg-petrol-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-cta"
                          title={`Zum Item ${m.item_code} springen und Vorlage erstellen`}
                        >
                          <svg className="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                          </svg>
                          Vorlage erstellen
                        </button>
                      ))}
                    </div>
                  )}
                </li>
              );
            })}
          </ol>
        )}
      </div>

      {/* Fortschritts-Pflanze (#106): wächst mit dem realen Bearbeitungsstand.
          Speist GrowthPlant mit answeredPct — bei 100 % blüht sie. */}
      <div className="rounded-xl border border-gray-200 bg-gradient-to-b from-white to-petrol-50 p-4 text-center">
        <div className="flex justify-center">
          <GrowthPlant progress={answeredPct} size={132} sway={answeredPct >= 100} />
        </div>
        <p className="mt-1 text-sm font-semibold text-petrol-900">
          {answeredPct >= 100
            ? "In voller Blüte — alles beantwortet."
            : answeredPct >= 50
              ? "Sie machen das großartig."
              : "Schritt für Schritt wächst Ihr Bild."}
        </p>
        <p className="mt-0.5 text-xs text-gray-500">
          {answeredPct} % geschafft — der Rest geht in Ihrem Tempo.
        </p>
        <span className="mt-2.5 inline-block rounded-full border border-green-200 bg-green-50 px-2.5 py-1 text-[11px] font-semibold text-green-700">
          🌱 wächst mit Ihrem Bearbeitungsstand — bei 100 % blüht sie 🌸
        </span>
      </div>
    </div>
  );
}
