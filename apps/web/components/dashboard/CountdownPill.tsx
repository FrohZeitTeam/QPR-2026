"use client";

/**
 * CountdownPill — Prüfungs-Countdown im Dashboard-Header (UI/UX-Plan §4).
 *
 * Datenquelle in dieser Reihenfolge:
 * 1. Eigener Prüfungstermin aus dem Prüfmodus (GET /api/pruefung/lage) —
 *    sobald die Org einen Termin gepflegt hat.
 * 2. Fallback: der MD-QPR-Geltungsbeginn 01.07.2026, solange er in der
 *    Zukunft liegt (danach verschwindet die Pille, statt rückwärts zu zählen).
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

const QPR_GELTUNGSBEGINN = new Date("2026-07-01T00:00:00");

interface PruefungLage {
  termin: string | null; // ISO-Datum des nächsten Prüfungstermins
  tage_bis: number | null;
}

function tageBis(d: Date): number {
  const heute = new Date();
  heute.setHours(0, 0, 0, 0);
  return Math.ceil((d.getTime() - heute.getTime()) / 86_400_000);
}

export function CountdownPill() {
  const [lage, setLage] = useState<PruefungLage | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    apiFetch<PruefungLage>("/api/pruefung/lage")
      .then((l) => setLage(l))
      .catch(() => setLage(null))
      .finally(() => setLoaded(true));
  }, []);

  if (!loaded) return null;

  // 1) Eigener Termin gepflegt → zählt auf diesen.
  if (lage?.termin && lage.tage_bis != null && lage.tage_bis >= 0) {
    const datum = new Date(lage.termin).toLocaleDateString("de-DE");
    return (
      <Link
        href="/cockpit/pruefung"
        className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
        title={`Prüfungstermin: ${datum}`}
      >
        <span aria-hidden>◔</span>
        {lage.tage_bis === 0
          ? "MD-Prüfung heute"
          : `MD-Prüfung in ${lage.tage_bis} Tag${lage.tage_bis === 1 ? "" : "en"}`}
      </Link>
    );
  }

  // 2) Fallback: Geltungsbeginn der neuen QPR.
  const tage = tageBis(QPR_GELTUNGSBEGINN);
  if (tage < 0) return null;
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border border-petrol-200 bg-petrol-50 px-3 py-1.5 text-xs font-semibold text-petrol-700"
      title="Ab dem 01.07.2026 prüft der MD nach der neuen Qualitätsprüfungs-Richtlinie."
    >
      <span aria-hidden>◔</span>
      {tage === 0 ? "Neue QPR gilt ab heute" : `Neue QPR in ${tage} Tag${tage === 1 ? "" : "en"}`}
    </span>
  );
}
