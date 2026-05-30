"use client";

/**
 * KiActionsPanel — KI-getriebene Maßnahmen je Readiness-Lücke (Issue #228).
 *
 * Lädt auf Knopfdruck die Vorschläge des Endpoints
 *   GET /api/readiness/assessments/{ref}/gaps/{gap_id}/ai-actions
 * (Backend cached 7 Tage je Lücken-Signatur — kein KI-Call-Sprudeln).
 *
 * Designentscheidungen:
 *   * On-Demand statt eager Load: die Lückenliste enthält oft 50+ Einträge —
 *     dauerhaftes Vorladen würde KI-Kosten + Wartezeit explodieren lassen.
 *   * Fehler-/Leer-Fallback ist STILL: zeigt nur einen Hinweis statt einer
 *     roten Alert-Box — die statischen Vorlagen-Aktionen darüber sind dann
 *     der primäre Handlungs-Pfad (kein UI-Lock-in für KI).
 *   * Keine Streaming-Animation: der Endpoint liefert in einem Rutsch.
 */

import { useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { KiActionsResponse } from "@/lib/types";

interface KiActionsPanelProps {
  /** Referenz (public_token oder numerische id) des Assessments. */
  assessmentRef: string;
  /** item_code ODER item_id der Lücke. */
  gapId: string;
}

// Visuelles Mapping Aufwand → Chip-Farbe.
const EFFORT_CLASS: Record<string, string> = {
  gering: "bg-green-100 text-green-800",
  mittel: "bg-yellow-100 text-yellow-800",
  hoch: "bg-red-100 text-red-800",
};

export function KiActionsPanel({ assessmentRef, gapId }: KiActionsPanelProps) {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<KiActionsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<KiActionsResponse>(
        `/api/readiness/assessments/${assessmentRef}/gaps/${encodeURIComponent(gapId)}/ai-actions`
      );
      setData(res);
    } catch (e) {
      // Fehler werden HIER inline gezeigt — keine Toast-Eskalation. Die
      // statischen Vorlagen-Aktionen darüber bleiben verfügbar.
      setError(
        e instanceof ApiRequestError
          ? e.detail
          : e instanceof Error
          ? e.message
          : "KI-Maßnahmen konnten nicht geladen werden."
      );
    } finally {
      setLoading(false);
    }
  }

  function toggle() {
    if (!open) {
      setOpen(true);
      if (data === null && !loading) {
        void load();
      }
    } else {
      setOpen(false);
    }
  }

  return (
    <div className="mt-3 border-t border-gray-100 pt-3">
      <button
        type="button"
        onClick={toggle}
        className="flex items-center gap-2 text-xs font-semibold text-petrol-700 hover:text-petrol-800"
        aria-expanded={open}
      >
        <svg
          className={`w-3.5 h-3.5 transition-transform ${open ? "rotate-90" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
        </svg>
        {open ? "KI-Maßnahmen ausblenden" : "KI-Maßnahmen anzeigen"}
      </button>

      {open && (
        <div className="mt-2">
          {loading && (
            <p className="text-xs text-gray-500 italic">
              KI erzeugt Vorschläge …
            </p>
          )}

          {!loading && error && (
            <p className="text-xs text-amber-700">
              {error} Bitte nutzen Sie die statischen Vorlagen-Aktionen oben.
            </p>
          )}

          {!loading && !error && data && (
            <KiActionsList data={data} />
          )}
        </div>
      )}
    </div>
  );
}

function KiActionsList({ data }: { data: KiActionsResponse }) {
  if (data.actions.length === 0) {
    return (
      <p className="text-xs text-gray-500 italic">
        {data.hint ??
          "Für diese Lücke konnten keine konkreten KI-Maßnahmen abgeleitet werden."}
      </p>
    );
  }

  return (
    <div className="space-y-2">
      {data.cached && (
        <p className="text-[11px] text-gray-400">Aus dem Cache geladen.</p>
      )}
      {data.actions.map((a, idx) => (
        <div
          key={`${a.title}-${idx}`}
          className="rounded border border-petrol-100 bg-petrol-50/40 p-2.5"
        >
          <div className="flex items-start justify-between gap-2">
            <p className="text-sm font-semibold text-gray-800 leading-snug">
              {a.title}
            </p>
            <span
              className={`shrink-0 text-[11px] font-medium px-1.5 py-0.5 rounded ${
                EFFORT_CLASS[a.effort_estimate] ?? "bg-gray-100 text-gray-700"
              }`}
            >
              {a.effort_estimate}
            </span>
          </div>
          <p className="mt-1 text-xs text-gray-700 leading-relaxed">
            {a.detail}
          </p>
          {a.links_to_template && (
            <p className="mt-1.5 text-[11px] text-petrol-700">
              Passende Vorlage: <span className="font-mono">{a.links_to_template}</span>
            </p>
          )}
        </div>
      ))}
    </div>
  );
}
