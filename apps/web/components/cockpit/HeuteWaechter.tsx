"use client";

/**
 * HeuteWächter — der ruhige Morgenblick (#14): „heute ist alles grün" oder eine
 * kurze, konkrete Liste fälliger Fristen (Dokumente) und Maßnahmen.
 * Bewusst beruhigend (kein Angst-Cockpit): Grün ist der Normalzustand.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import type { CockpitToday } from "@/lib/types";

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function fristLabel(tage: number): { text: string; tone: "rot" | "orange" } {
  if (tage < 0) {
    const d = -tage;
    return { text: `überfällig seit ${d} ${d === 1 ? "Tag" : "Tagen"}`, tone: "rot" };
  }
  if (tage === 0) return { text: "heute fällig", tone: "rot" };
  return { text: `fällig in ${tage} ${tage === 1 ? "Tag" : "Tagen"}`, tone: "orange" };
}

const TONE_PILL: Record<"rot" | "orange", string> = {
  rot: "bg-red-100 text-red-800",
  orange: "bg-orange-100 text-orange-800",
};

export function HeuteWaechter() {
  const [data, setData] = useState<CockpitToday | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<CockpitToday>("/api/cockpit/today")
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) return null;

  if (data.alles_gruen) {
    return (
      <div className="rounded-xl border border-green-300 bg-green-50/70 p-5 flex items-center gap-4">
        <div className="w-11 h-11 rounded-full bg-ampel-gruen text-white flex items-center justify-center text-xl shrink-0" aria-hidden>
          ✓
        </div>
        <div>
          <p className="text-base font-semibold text-green-900">Heute ist alles grün</p>
          <p className="text-sm text-green-800/80">
            Keine Fristen, Maßnahmen oder Nachweis-Abläufe offen — Ihr Dienst ist auf Kurs.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-amber-300 bg-amber-50/60 p-5">
      <div className="flex items-center gap-3 mb-3">
        <span className="text-xl" aria-hidden>📋</span>
        <p className="text-base font-semibold text-gray-900">
          {data.total} {data.total === 1 ? "Sache braucht" : "Dinge brauchen"} heute Ihre Aufmerksamkeit
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {data.dokumente.length > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1.5">
              Dokumente &amp; Fristen
            </p>
            <ul className="space-y-1.5">
              {data.dokumente.map((d) => {
                const f = fristLabel(d.tage_bis);
                return (
                  <li key={`doc-${d.id}`}>
                    <Link
                      href="/dokumente"
                      className="flex items-center justify-between gap-2 rounded-lg bg-white border border-gray-200 px-3 py-2 hover:border-petrol-400 transition-colors"
                    >
                      <span className="text-sm text-gray-800 truncate">{d.title}</span>
                      <span className={`shrink-0 text-[11px] font-medium px-1.5 py-0.5 rounded ${TONE_PILL[f.tone]}`}>
                        {f.text}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        {data.massnahmen.length > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1.5">
              Offene Maßnahmen
            </p>
            <ul className="space-y-1.5">
              {data.massnahmen.map((m) => {
                const f = fristLabel(m.tage_bis);
                return (
                  <li key={`act-${m.id}`}>
                    <Link
                      href={`/ereignisse/${m.event_id}`}
                      className="flex items-center justify-between gap-2 rounded-lg bg-white border border-gray-200 px-3 py-2 hover:border-petrol-400 transition-colors"
                    >
                      <span className="text-sm text-gray-800 truncate">
                        {m.action_text}
                        <span className="text-gray-400"> · {m.event_title}</span>
                      </span>
                      <span className={`shrink-0 text-[11px] font-medium px-1.5 py-0.5 rounded ${TONE_PILL[f.tone]}`} title={`Fällig: ${fmtDate(m.due_date)}`}>
                        {f.text}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        {(data.weiterbildungen?.length ?? 0) > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-1.5">
              Ablaufende Nachweise
            </p>
            <ul className="space-y-1.5">
              {data.weiterbildungen.map((w) => {
                const f = fristLabel(w.tage_bis);
                return (
                  <li key={`wb-${w.mitarbeiter_id}-${w.weiterbildungs_typ}`}>
                    <Link
                      href={`/mitarbeiter/${w.mitarbeiter_id}`}
                      className="flex items-center justify-between gap-2 rounded-lg bg-white border border-gray-200 px-3 py-2 hover:border-petrol-400 transition-colors"
                    >
                      <span className="text-sm text-gray-800 truncate">
                        {w.mitarbeiter_name}
                        <span className="text-gray-400"> · {w.weiterbildungs_typ}</span>
                      </span>
                      <span className={`shrink-0 text-[11px] font-medium px-1.5 py-0.5 rounded ${TONE_PILL[f.tone]}`} title={`Gültig bis: ${fmtDate(w.gueltig_bis)}`}>
                        {f.text}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
      </div>

      {data.pruefung_in_tagen != null && (
        <p className="mt-3 text-sm text-gray-700">
          <Link href="/cockpit/pruefung" className="font-medium text-petrol-700 hover:underline">
            MD-Prüfung in {data.pruefung_in_tagen}{" "}
            {data.pruefung_in_tagen === 1 ? "Tag" : "Tagen"} →
          </Link>
        </p>
      )}
    </div>
  );
}
