"use client";

/**
 * ReadinessCard — kompakte MD-Readiness-Karte auf dem Lage-Dashboard.
 *
 * Der Readiness-Check ist das anlassbezogene Prüfungs-Modul; auf der
 * Startseite zeigt er nur Stand und Einstieg — die Tiefe lebt auf /readiness.
 * Zeigt den laufenden Check (Titel + Status), sonst den letzten
 * abgeschlossenen, sonst eine ruhige Start-Aufforderung.
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import type { AssessmentListItem } from "@/lib/types";

export function ReadinessCard() {
  const [assessments, setAssessments] = useState<AssessmentListItem[] | null>(null);

  useEffect(() => {
    apiFetch<AssessmentListItem[]>("/api/readiness/assessments")
      .then(setAssessments)
      .catch(() => setAssessments([]));
  }, []);

  const active = assessments?.find((a) => a.status === "in_progress") ?? null;
  const last = assessments?.find((a) => a.status !== "in_progress") ?? null;

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 flex flex-col">
      <div className="flex items-center justify-between mb-3.5">
        <h3 className="text-base font-bold text-petrol-900 m-0">MD-Readiness</h3>
        <Link href="/readiness" className="text-sm text-cta hover:underline">
          {active ? "Fortsetzen →" : "Zum Check →"}
        </Link>
      </div>

      {assessments === null ? (
        <div className="h-16 animate-pulse rounded-lg bg-gray-100" />
      ) : active ? (
        <div className="flex items-start gap-3 rounded-lg bg-petrol-50 p-3.5">
          <span className="mt-0.5 h-2.5 w-2.5 shrink-0 rounded-full bg-cta animate-pulse" aria-hidden />
          <div className="min-w-0">
            <p className="m-0 truncate text-sm font-semibold text-petrol-900">
              {active.title ?? `MD-Vorbereitung ${active.pruefjahr}`}
            </p>
            <p className="m-0 mt-0.5 text-xs text-gray-600">
              Selbsteinschätzung läuft — zuletzt bearbeitet{" "}
              {new Date(active.updated_at).toLocaleDateString("de-DE")}
            </p>
          </div>
        </div>
      ) : last ? (
        <div className="rounded-lg bg-gray-50 p-3.5">
          <p className="m-0 truncate text-sm font-semibold text-petrol-900">
            {last.title ?? `MD-Vorbereitung ${last.pruefjahr}`}
          </p>
          <p className="m-0 mt-0.5 text-xs text-gray-600">
            Abgeschlossen{" "}
            {last.completed_at
              ? new Date(last.completed_at).toLocaleDateString("de-DE")
              : "—"}{" "}
            · für eine Nachprüfung neuen Check starten
          </p>
        </div>
      ) : (
        <div className="rounded-lg bg-gray-50 p-3.5">
          <p className="m-0 text-sm text-gray-700">
            Noch kein Check gestartet. Die geführte Selbsteinschätzung zeigt
            Ihnen vor der MD-Prüfung, wo Sie stehen — Qualitätsbereich für
            Qualitätsbereich.
          </p>
        </div>
      )}

      <p className="m-0 mt-3 text-[11px] leading-relaxed text-gray-400">
        Anlassbezogenes Prüfungs-Modul — Ihre dauerhafte Pflichtenlage führt das{" "}
        <Link href="/cockpit/atlas" className="underline hover:text-petrol-700">
          Pflichten-Cockpit
        </Link>
        .
      </p>
    </div>
  );
}
