"use client";

/**
 * VerlaufTrend (#Versionierung) — Jahres-Verlauf der abgeschlossenen
 * Readiness-Checks: pro Prüfjahr der zuletzt abgeschlossene Stand mit
 * Gesamt-Ampel/Bearbeitungsstand, QB-Ampeln und der Veränderung zum Vorjahr,
 * damit Verbesserungen über die Jahre erkennbar werden.
 *
 * Issue #107: Der Bereich soll als **Verlauf** (Trendlinie über die Zeit)
 * erkennbar sein — nicht als „hier weitermachen". Daher:
 *  - Header trägt klar das Wort „Verlauf ansehen" und ein Trend-Icon.
 *  - Echtes Liniendiagramm (SVG) über alle abgeschlossenen Snapshots.
 *  - Bei nur einem Snapshot statt leerer Kurve ein erklärender Hinweis
 *    („Trend wird ab dem 2. Snapshot sichtbar").
 *  - Karten sind als „Ansehen" gekennzeichnet (kein CTA-Look).
 */

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import type { AmpelValue, VerlaufJahr, VerlaufResponse } from "@/lib/types";
import { ampelTone, qbLabel, TONE_CHIP_CLASS } from "@/lib/qb-labels";
import { AmpelBadge } from "@/components/ui/Ampel";
import { Spinner } from "@/components/ui";

function fmtDate(iso: string | null): string {
  if (!iso) return "–";
  return new Intl.DateTimeFormat("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date(iso));
}

/** Backend-Ampel ("grau"/"n/a"/…) auf den 4-Werte-Typ der AmpelBadge abbilden. */
function toAmpelValue(a: string): AmpelValue {
  if (a === "gruen" || a === "gelb" || a === "rot") return a;
  return "n/a";
}

const CHANGE_META: Record<string, { icon: string; cls: string; sr: string }> = {
  besser: { icon: "▲", cls: "text-ampel-gruen", sr: "verbessert" },
  schlechter: { icon: "▼", cls: "text-ampel-rot", sr: "verschlechtert" },
  gleich: { icon: "", cls: "text-gray-400", sr: "unverändert" },
};

// ─── Trend-Linien-Diagramm ───────────────────────────────────────────────────

interface TrendPoint {
  pruefjahr: number;
  score: number; // 0..1
  ampel: AmpelValue;
}

/**
 * Schlankes SVG-Liniendiagramm — keine externe Chart-Lib nötig, damit der
 * Verlauf wirklich als Kurve über die Zeit erkennbar wird (#107).
 */
function TrendChart({ points }: { points: TrendPoint[] }) {
  // Layout
  const W = 560;
  const H = 160;
  const PAD_L = 36;
  const PAD_R = 16;
  const PAD_T = 12;
  const PAD_B = 28;
  const innerW = W - PAD_L - PAD_R;
  const innerH = H - PAD_T - PAD_B;

  // X-Skala: gleichmäßig über die Snapshots
  const xFor = (i: number) =>
    PAD_L + (points.length === 1 ? innerW / 2 : (i * innerW) / (points.length - 1));
  // Y-Skala: 0..100 % Bearbeitungsstand (immer fixer Bereich → vergleichbar)
  const yFor = (score: number) =>
    PAD_T + innerH - Math.max(0, Math.min(1, score)) * innerH;

  const pathD = points
    .map((p, i) => `${i === 0 ? "M" : "L"}${xFor(i)},${yFor(p.score)}`)
    .join(" ");

  // Y-Achse: 0/50/100 %
  const yTicks = [0, 0.5, 1];

  const fill: Record<AmpelValue, string> = {
    gruen: "var(--color-ampel-gruen, #16a34a)",
    gelb: "var(--color-ampel-gelb, #eab308)",
    rot: "var(--color-ampel-rot, #dc2626)",
    "n/a": "#9ca3af",
  };

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Trendlinie des Bearbeitungsstands über die Prüfjahre"
      className="w-full h-auto"
    >
      {/* Gitterlinien */}
      {yTicks.map((t) => (
        <g key={t}>
          <line
            x1={PAD_L}
            x2={W - PAD_R}
            y1={yFor(t)}
            y2={yFor(t)}
            stroke="#e5e7eb"
            strokeDasharray={t === 0 || t === 1 ? "0" : "3 3"}
          />
          <text
            x={PAD_L - 6}
            y={yFor(t) + 3}
            textAnchor="end"
            fontSize="10"
            fill="#9ca3af"
          >
            {Math.round(t * 100)}%
          </text>
        </g>
      ))}

      {/* Linie */}
      {points.length > 1 && (
        <path
          d={pathD}
          fill="none"
          stroke="var(--color-petrol-600, #0e7490)"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      )}

      {/* Punkte + X-Beschriftung */}
      {points.map((p, i) => (
        <g key={`${p.pruefjahr}-${i}`}>
          <circle
            cx={xFor(i)}
            cy={yFor(p.score)}
            r={4.5}
            fill={fill[p.ampel] ?? fill["n/a"]}
            stroke="white"
            strokeWidth={1.5}
          >
            <title>
              {p.pruefjahr}: {Math.round(p.score * 100)}% Bearbeitungsstand
            </title>
          </circle>
          <text
            x={xFor(i)}
            y={H - 8}
            textAnchor="middle"
            fontSize="11"
            fill="#6b7280"
          >
            {p.pruefjahr}
          </text>
        </g>
      ))}
    </svg>
  );
}

function VerlaufRow({
  jahr,
  onOpen,
}: {
  jahr: VerlaufJahr;
  onOpen: () => void;
}) {
  const qbKeys = Object.keys(jahr.qb_ampeln).sort();
  const besser = Object.values(jahr.qb_changes).filter((c) => c === "besser").length;
  const schlechter = Object.values(jahr.qb_changes).filter((c) => c === "schlechter").length;
  const hasPrev = jahr.score_delta !== null || Object.keys(jahr.qb_changes).length > 0;

  return (
    <button
      type="button"
      onClick={onOpen}
      title="Abgeschlossenen Stand ansehen (nur Lesen)"
      aria-label={`Stand ${jahr.pruefjahr} ansehen (read-only)`}
      className="w-full text-left bg-white border border-gray-200 rounded-lg p-4 hover:border-petrol-300 hover:shadow-sm transition-all group focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1"
    >
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="flex items-baseline gap-2">
          <span className="text-2xl font-bold text-petrol-800 tabular-nums">
            {jahr.pruefjahr}
          </span>
          <span className="text-xs text-gray-400">
            Stand {fmtDate(jahr.completed_at)}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <AmpelBadge value={toAmpelValue(jahr.overall_ampel)} score={jahr.overall_score} size="sm" />
          {/* Read-only-Indikator: macht klar, dass Klick zur Ansicht führt — nicht zum Fortsetzen. */}
          <span
            className="inline-flex items-center gap-1 rounded-md bg-gray-100 px-1.5 py-0.5 text-[11px] font-medium text-gray-500"
            title="Abgeschlossen — nur lesen"
          >
            <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 11v3m-6-3a2 2 0 012-2h8a2 2 0 012 2v6a2 2 0 01-2 2H8a2 2 0 01-2-2v-6zm2-2V7a4 4 0 118 0v2" />
            </svg>
            Nur Ansicht
          </span>
        </div>
      </div>

      {/* Veränderung zum Vorjahr */}
      {hasPrev && (
        <div className="mt-2 flex items-center gap-3 text-xs flex-wrap">
          {besser > 0 && (
            <span className="inline-flex items-center gap-1 text-ampel-gruen font-medium">
              <span aria-hidden>▲</span> {besser} Bereich{besser === 1 ? "" : "e"} verbessert
            </span>
          )}
          {schlechter > 0 && (
            <span className="inline-flex items-center gap-1 text-ampel-rot font-medium">
              <span aria-hidden>▼</span> {schlechter} Bereich{schlechter === 1 ? "" : "e"} verschlechtert
            </span>
          )}
          {besser === 0 && schlechter === 0 && (
            <span className="text-gray-400">Ampeln unverändert ggü. Vorjahr</span>
          )}
        </div>
      )}

      {/* QB-Ampeln je Bereich */}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {qbKeys.map((qb) => {
          const tone = ampelTone(jahr.qb_ampeln[qb]);
          const change = jahr.qb_changes[qb];
          const meta = change ? CHANGE_META[change] : undefined;
          return (
            <span
              key={qb}
              className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium ${TONE_CHIP_CLASS[tone]}`}
              title={`${qbLabel(qb)}${meta && meta.sr !== "unverändert" ? ` — ${meta.sr} ggü. Vorjahr` : ""}`}
            >
              {qb}
              {meta && meta.icon && (
                <span className={meta.cls} aria-label={meta.sr}>
                  {meta.icon}
                </span>
              )}
            </span>
          );
        })}
      </div>

      <div className="mt-2 text-[11px] text-gray-400 inline-flex items-center gap-1">
        Klicken zum Ansehen
        <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
        </svg>
      </div>
    </button>
  );
}

export function VerlaufTrend() {
  const router = useRouter();
  const [data, setData] = useState<VerlaufResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<VerlaufResponse>("/api/readiness/verlauf")
      .then(setData)
      .catch(() => setData({ jahre: [], anzahl_jahre: 0 }))
      .finally(() => setLoading(false));
  }, []);

  // Trend-Punkte chronologisch (aufsteigend) aus den Jahres-Snapshots.
  const trendPoints = useMemo<TrendPoint[]>(() => {
    if (!data) return [];
    return [...data.jahre]
      .filter((j) => j.overall_score !== null)
      .sort((a, b) => a.pruefjahr - b.pruefjahr)
      .map((j) => ({
        pruefjahr: j.pruefjahr,
        score: j.overall_score ?? 0,
        ampel: toAmpelValue(j.overall_ampel),
      }));
  }, [data]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-20 text-petrol-600">
        <Spinner size={24} />
      </div>
    );
  }
  if (!data || data.anzahl_jahre === 0) return null;

  const onlyOne = trendPoints.length < 2;

  return (
    <section aria-labelledby="verlauf-heading" className="space-y-3">
      <div className="flex items-start gap-2">
        <svg className="h-4 w-4 text-petrol-600 mt-0.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3 17l6-6 4 4 8-8" />
          <path strokeLinecap="round" strokeLinejoin="round" d="M14 7h7v7" />
        </svg>
        <div>
          <h2 id="verlauf-heading" className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
            Verlauf &amp; Trend{" "}
            <span className="ml-1 normal-case tracking-normal text-[11px] font-normal text-gray-400">
              (ansehen, nicht fortsetzen)
            </span>
          </h2>
          <p className="text-xs text-gray-500 mt-1">
            Trendlinie Ihres Bearbeitungsstands über die abgeschlossenen Prüfjahre.
            Klick auf einen Eintrag öffnet den jeweiligen Stand <em>nur zum Ansehen</em>.
          </p>
        </div>
      </div>

      {/* Trend-Chart bzw. Hinweis, falls noch keine 2 Snapshots vorliegen. */}
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        {onlyOne ? (
          <div className="flex items-center gap-3 text-sm text-gray-600">
            <svg className="h-5 w-5 text-petrol-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>
              Trend wird ab dem 2. Snapshot sichtbar — bisher liegt nur ein
              abgeschlossener Stand vor.
            </span>
          </div>
        ) : (
          <TrendChart points={trendPoints} />
        )}
      </div>

      <div className="space-y-2">
        {data.jahre.map((jahr) => (
          <VerlaufRow
            key={jahr.assessment_id}
            jahr={jahr}
            onOpen={() => router.push(`/readiness/${jahr.public_token}`)}
          />
        ))}
      </div>
    </section>
  );
}
