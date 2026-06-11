"use client";

/**
 * AtlasTopBar — grosse Top-Bar des Cockpit-Atlas-Redesigns.
 *
 * Linke Spalte: Breadcrumb + Titel + Subtitle.
 * Rechte Spalte: Score-Donut (Compliance %) und 4 Inferenz-Stat-Tiles
 * ("26 gelten / 21 erforderlich / 3 anlassbezogen / 1 klaerung-noetig").
 *
 * Score-Donut wird inline als SVG gezeichnet — kein chart-lib-Import, damit
 * der Cockpit-Bundle schlank bleibt und ohne Hydration-Glitch rendert.
 *
 * Wenn `score` null ist (noch nicht geladen oder kein bewertbares
 * Set vorhanden), faellt der Donut auf 0% mit grauem Ring und
 * "noch nicht bewertet"-Label zurueck — explizit, niemals stillschweigend
 * eine grosse "0%"-Zahl anzeigen.
 */

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { ComplianceScore } from "@/hooks/useAtlasPflichten";

interface AtlasStand {
  snapshot_date: string | null;
  pflichten_gesamt: number;
  freigegeben: number;
  juristisch_geprueft: boolean;
}

function formatStandDatum(iso: string | null): string | null {
  if (!iso) return null;
  const [y, m, d] = iso.split("-");
  return y && m && d ? `${d}.${m}.${y}` : iso;
}

interface AtlasTopBarProps {
  score: ComplianceScore | null;
  /** Anzahl der Pflichten, die FUER DIESE ORG gelten (relevante Liste). */
  pflichtenGelten: number;
  /** Anzahl Pflichten mit Status 'erforderlich'. */
  erforderlich: number;
  /** Anzahl Pflichten mit Status 'anlassbezogen'. */
  anlassbezogen: number;
  /** Anzahl Pflichten mit Status 'klaerung-noetig' (pulst). */
  klaerungNoetig: number;
  isLoading?: boolean;
}

const RADIUS = 50;
const CIRC = 2 * Math.PI * RADIUS;

function ScoreDonut({ score }: { score: ComplianceScore | null }) {
  const pct = score?.score_prozent ?? null;
  const ringPct = pct ?? 0;
  const dashOffset = CIRC * (1 - ringPct / 100);
  const ringColor = pct === null ? "#BDC3C7" : "#1A5276";
  const label = pct === null ? "—" : `${Math.round(pct)}%`;

  return (
    <svg viewBox="0 0 120 120" className="h-24 w-24 flex-shrink-0" aria-hidden="true">
      <circle cx="60" cy="60" r={RADIUS} stroke="#ECF0F1" strokeWidth="12" fill="none" />
      <circle
        cx="60"
        cy="60"
        r={RADIUS}
        stroke={ringColor}
        strokeWidth="12"
        fill="none"
        strokeLinecap="round"
        strokeDasharray={CIRC}
        strokeDashoffset={dashOffset}
        transform="rotate(-90 60 60)"
      />
      <text x="60" y="62" textAnchor="middle" fontSize="22" fontWeight={700} fill="#154360">
        {label}
      </text>
      <text x="60" y="80" textAnchor="middle" fontSize="9" fill="#5D6D7E">
        Compliance
      </text>
    </svg>
  );
}

function vergleichLine(score: ComplianceScore | null): {
  label: string;
  delta: string | null;
  tone: "ok" | "warn" | "neutral";
} {
  if (!score) return { label: "Wird berechnet …", delta: null, tone: "neutral" };
  if (score.score_prozent === null) {
    return { label: "Noch nicht bewertbar", delta: null, tone: "neutral" };
  }
  // Mock-Orientierungswert NIE als Vergleich anzeigen (R15/R16): ein
  // erfundenes „−64 Prozentpunkte unter Median" in Rot demotiviert grundlos.
  if (score.branchen_median_quelle === "mock") {
    return {
      label: `${score.erfuellte_pflichten} von ${score.bewertbare_pflichten} Pflichten erfüllt`,
      delta: null,
      tone: "neutral",
    };
  }
  const median = score.branchen_median;
  const diff = Math.round(score.score_prozent - median);
  if (diff === 0) return { label: `Branchen-Median ${median}%`, delta: "auf dem Median", tone: "neutral" };
  if (diff > 0) {
    return {
      label: `vs. Branchen-Median ${median}%`,
      delta: `+${diff} Prozentpunkte besser`,
      tone: "ok",
    };
  }
  return {
    label: `vs. Branchen-Median ${median}%`,
    delta: `${diff} Prozentpunkte unter Median`,
    tone: "warn",
  };
}

export function AtlasTopBar({
  score,
  pflichtenGelten,
  erforderlich,
  anlassbezogen,
  klaerungNoetig,
  isLoading = false,
}: AtlasTopBarProps) {
  const v = vergleichLine(score);

  const [stand, setStand] = useState<AtlasStand | null>(null);
  useEffect(() => {
    apiFetch<AtlasStand>("/api/cockpit/atlas/stand")
      .then(setStand)
      .catch(() => setStand(null));
  }, []);

  return (
    <header className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_auto] lg:items-end">
      <div>
        <p className="text-xs uppercase tracking-widest text-gray-500">
          Pflichten
        </p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight text-petrol-800 sm:text-4xl">
          Pflichten-Cockpit
        </h1>
        <p className="mt-2 max-w-xl text-base leading-relaxed text-gray-600">
          Was für Ihren Dienst gilt — gefiltert nach Leistungen, Rollen und
          Betriebsgröße.
        </p>
        {stand && stand.juristisch_geprueft && (
          <p className="mt-2 inline-flex items-center gap-1.5 text-xs text-gray-500">
            <svg className="h-3.5 w-3.5 text-ampel-gruen" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Atlas-Stand {formatStandDatum(stand.snapshot_date) ?? "—"} · {stand.pflichten_gesamt} Pflichten, juristisch geprüft
          </p>
        )}
      </div>

      <div className="flex flex-col gap-3 md:flex-row md:items-stretch">
        {/* Score-Donut */}
        <div className="flex min-w-[18rem] items-center gap-3 rounded-xl border border-petrol-100 bg-gradient-to-br from-petrol-50/60 to-white px-5 py-3">
          <ScoreDonut score={score} />
          <div className="min-w-0">
            <div className="text-xs uppercase tracking-wide text-gray-500">
              Ihr Score
            </div>
            <div className="mt-0.5 text-sm text-gray-700">{v.label}</div>
            {v.delta && (
              <div
                className={`mt-1 text-xs font-semibold ${
                  v.tone === "ok"
                    ? "text-green-700"
                    : v.tone === "warn"
                      ? "text-orange-700"
                      : "text-gray-600"
                }`}
              >
                {v.delta}
              </div>
            )}
            {isLoading && !score && (
              <div className="mt-1 text-[11px] text-gray-400">lädt …</div>
            )}
          </div>
        </div>

        {/* Inferenz-Stat-Tiles */}
        <div className="grid flex-1 grid-cols-2 gap-2 xl:grid-cols-4">
          <div className="rounded-lg border border-petrol-700 bg-gradient-to-b from-petrol-700 to-petrol-800 px-3 py-2.5 text-center text-white">
            <div className="text-2xl font-bold leading-tight">
              {pflichtenGelten}
            </div>
            <div className="mt-0.5 text-[11px] leading-snug text-petrol-100">
              Pflichten gelten für Sie
            </div>
          </div>
          <div className="rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-center">
            <div className="text-2xl font-bold leading-tight text-red-700">
              {erforderlich}
            </div>
            <div className="mt-0.5 text-[11px] leading-snug text-gray-500">
              erforderlich
            </div>
          </div>
          <div className="rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-center">
            <div className="text-2xl font-bold leading-tight text-orange-700">
              {anlassbezogen}
            </div>
            <div className="mt-0.5 text-[11px] leading-snug text-gray-500">
              anlassbezogen-später
            </div>
          </div>
          <div className="rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-center">
            <div
              className={`text-2xl font-bold leading-tight text-orange-700 ${
                klaerungNoetig > 0 ? "animate-pulse" : ""
              }`}
            >
              {klaerungNoetig}
            </div>
            <div className="mt-0.5 text-[11px] leading-snug text-gray-500">
              klärung-nötig
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
