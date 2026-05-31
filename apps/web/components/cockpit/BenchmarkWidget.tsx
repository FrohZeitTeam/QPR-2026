"use client";

/**
 * BenchmarkWidget (Issue #262) — Compliance-Score + Branchen-Vergleich.
 *
 * Visualisiert den Rückgabewert von GET /api/cockpit/atlas/score:
 *   - score_prozent (null → eigene „Noch nicht bewertbar"-State, KEIN 0%)
 *   - Vergleich gegen Branchen-Median (Mock-Werte bis echte Daten vorliegen)
 *   - Status-Verteilung als Mini-Statistik
 *
 * Mock-Disclaimer-Regel:
 *   Wenn branchen_median_quelle === 'mock' MUSS der Disclaimer sichtbar
 *   gerendert werden. Sonst zitiert der User den Vergleichswert als Faktum
 *   gegenüber MD/Aufsicht — riskant. Ausnahme: bei score=null/vergleich=
 *   'nicht-bewertbar' wird stattdessen der „bitte Status hinzufügen"-Hint
 *   gezeigt (der Mock-Wert ist dort eh irrelevant).
 *
 * Farb-Codes (score >= 75 grün, 50-74 gelb-orange, < 50 rot, null grau)
 * sind bewusst weicher als bei StatusBadge — der Score ist ein
 * aggregierter Reife-Indikator, kein Mahn-Signal.
 */

import { Card, CardBody } from "@/components/ui";
import type { ComplianceScore } from "@/hooks/useAtlasPflichten";

interface BenchmarkWidgetProps {
  score: ComplianceScore | null;
  isLoading: boolean;
  error: string | null;
}

// ─── Score-Tier-Bestimmung ─────────────────────────────────────────────────

type ScoreTier = "stark" | "mittel" | "schwach" | "leer";

function scoreTier(s: number | null): ScoreTier {
  if (s === null) return "leer";
  if (s >= 75) return "stark";
  if (s >= 50) return "mittel";
  return "schwach";
}

const SCORE_RING: Record<ScoreTier, string> = {
  stark: "ring-petrol-500/40 bg-petrol-50 text-petrol-700",
  mittel: "ring-yellow-400/50 bg-yellow-50 text-yellow-800",
  schwach: "ring-red-400/50 bg-red-50 text-red-700",
  leer: "ring-gray-300 bg-gray-50 text-gray-500",
};

// ─── Status-Verteilung: Labels + Farben ────────────────────────────────────

interface StatusBucket {
  key: string;
  label: string;
  // Tailwind-Farbklassen für den Mini-Bar-Segment-Hintergrund
  swatch: string;
}

const STATUS_BUCKETS: StatusBucket[] = [
  { key: "erfuellt", label: "Erfüllt", swatch: "bg-green-500" },
  { key: "in-arbeit", label: "In Arbeit", swatch: "bg-petrol-500" },
  { key: "erforderlich", label: "Erforderlich", swatch: "bg-red-500" },
  { key: "anlassbezogen", label: "Anlassbezogen", swatch: "bg-yellow-500" },
  { key: "klaerung-noetig", label: "Klärung nötig", swatch: "bg-orange-500" },
  { key: "nicht-erforderlich", label: "Nicht erforderlich", swatch: "bg-gray-400" },
];

// ─── Vergleichs-String → human-readable ────────────────────────────────────

/**
 * Backend gibt einen technischen Vergleichs-Token zurück. Wir parsen die drei
 * bekannten Muster (besser/schlechter/median) und mappen sie auf einen
 * deutschen Satz. Unbekannte/zukünftige Werte fallen durch und werden
 * wörtlich gerendert — robuster als ein crashender Pattern-Switch.
 */
function vergleichLabel(vergleich: string, median: number): {
  text: string;
  tone: "positive" | "neutral" | "warn" | "muted";
} {
  if (vergleich === "nicht-bewertbar") {
    return { text: "Vergleich noch nicht möglich", tone: "muted" };
  }
  if (vergleich === "median") {
    return {
      text: `Im Branchen-Median (${median}%)`,
      tone: "neutral",
    };
  }
  const besser = /^besser-als-median-um-(\d+)-prozentpunkte$/.exec(vergleich);
  if (besser) {
    return {
      text: `${besser[1]} Prozentpunkte über dem Branchen-Median (${median}%)`,
      tone: "positive",
    };
  }
  const schlechter = /^schlechter-als-median-um-(\d+)-prozentpunkte$/.exec(vergleich);
  if (schlechter) {
    return {
      text: `${schlechter[1]} Prozentpunkte unter dem Branchen-Median (${median}%)`,
      tone: "warn",
    };
  }
  // Defensive: zukünftige Backend-Token nicht crashen lassen
  return { text: vergleich, tone: "muted" };
}

const VERGLEICH_TONE_CLASS: Record<
  "positive" | "neutral" | "warn" | "muted",
  string
> = {
  positive: "text-petrol-700",
  neutral: "text-gray-700",
  warn: "text-red-700",
  muted: "text-gray-500",
};

// ─── Component ─────────────────────────────────────────────────────────────

export function BenchmarkWidget({
  score,
  isLoading,
  error,
}: BenchmarkWidgetProps) {
  // Score-Fehler darf das Cockpit NICHT blockieren — eigene weiche Fallback-Card.
  if (error && !score) {
    return (
      <Card>
        <CardBody>
          <p className="text-sm text-gray-500">
            Compliance-Score gerade nicht verfügbar: {error}
          </p>
        </CardBody>
      </Card>
    );
  }

  // Erst-Laden (noch kein Score und kein Fehler) — Skeleton-artiger Platzhalter
  if (!score) {
    return (
      <Card>
        <CardBody>
          <div className="flex items-center gap-4">
            <div className="h-20 w-20 animate-pulse rounded-full bg-gray-100" />
            <div className="flex-1 space-y-2">
              <div className="h-4 w-40 animate-pulse rounded bg-gray-100" />
              <div className="h-3 w-56 animate-pulse rounded bg-gray-100" />
            </div>
          </div>
        </CardBody>
      </Card>
    );
  }

  // Defensiv (Review-Fix): wenn Backend score!=null aber vergleich='nicht-bewertbar'
  // liefert (Vertragsbruch), zeigen wir den leer-Tier — sonst rendert der Kreis
  // eine Zahl, während daneben "Noch nicht bewertbar" steht.
  const effectiveScore =
    score.vergleich === "nicht-bewertbar" ? null : score.score_prozent;
  const tier = scoreTier(effectiveScore);
  const istBewertbar = score.vergleich !== "nicht-bewertbar" && effectiveScore !== null;
  const istMock = score.branchen_median_quelle === "mock";
  const vergleich = vergleichLabel(score.vergleich, score.branchen_median);

  return (
    <Card>
      <CardBody>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          {/* Score-Kreis */}
          <div
            className={`flex h-24 w-24 shrink-0 flex-col items-center justify-center rounded-full ring-4 ${SCORE_RING[tier]}`}
            aria-label={
              score.score_prozent === null
                ? "Score noch nicht bewertbar"
                : `Compliance-Score ${score.score_prozent} Prozent`
            }
          >
            {effectiveScore === null ? (
              <span className="text-2xl font-bold">—</span>
            ) : (
              <span className="text-3xl font-bold leading-none">
                {effectiveScore}
                <span className="text-base font-medium">%</span>
              </span>
            )}
          </div>

          {/* Text-Block rechts vom Kreis */}
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
              <h2 className="text-base font-semibold text-petrol-800">
                Compliance-Stand
              </h2>
              <span
                className={`text-sm ${VERGLEICH_TONE_CLASS[vergleich.tone]}`}
                data-testid="benchmark-vergleich"
              >
                {istBewertbar
                  ? vergleich.text
                  : "Noch nicht bewertbar"}
              </span>
            </div>

            {/* Numerik */}
            <p className="mt-1 text-xs text-gray-600">
              {score.erfuellte_pflichten} von {score.bewertbare_pflichten}{" "}
              bewertbaren Pflichten erfüllt
              {score.relevante_pflichten !== score.bewertbare_pflichten && (
                <>
                  {" "}
                  <span className="text-gray-400">
                    ({score.relevante_pflichten} relevant insgesamt)
                  </span>
                </>
              )}
            </p>

            {/* Hint wenn score nicht bewertbar */}
            {!istBewertbar && (
              <p className="mt-2 rounded-md border border-gray-200 bg-gray-50 px-3 py-2 text-xs text-gray-600">
                Bitte fügen Sie Pflicht-Status hinzu, damit der Compliance-Score
                berechnet werden kann.
              </p>
            )}

            {/* Mock-Disclaimer (Review-Fix #262): IMMER sichtbar wenn Quelle='mock',
                auch im nicht-bewertbar-Pfad. Compliance-Hinweis darf nicht
                versteckt werden — User könnte den Wert sonst gegenüber MD/Aufsicht
                zitieren. Amber-Banner konsistent zum versteckte-Pflichten-Banner. */}
            {istMock && (
              <p
                className="mt-2 inline-flex items-center gap-1.5 rounded-md border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs text-amber-900"
                data-testid="benchmark-mock-disclaimer"
              >
                <svg className="h-3.5 w-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4a2 2 0 00-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z" />
                </svg>
                Branchen-Median ist heute eine Orientierungs-Schätzung — echte Benchmark-Daten in Vorbereitung.
              </p>
            )}
          </div>
        </div>

        {/* Status-Verteilung als Mini-Bar + Legende */}
        {score.bewertbare_pflichten > 0 && (
          <StatusVerteilungBar verteilung={score.status_verteilung} />
        )}

        {isLoading && (
          <p className="mt-3 text-xs text-gray-400">Aktualisiere …</p>
        )}
      </CardBody>
    </Card>
  );
}

// ─── Mini-Bar-Chart ────────────────────────────────────────────────────────

function StatusVerteilungBar({
  verteilung,
}: {
  verteilung: Record<string, number>;
}) {
  const total = Object.values(verteilung).reduce((a, b) => a + b, 0);
  if (total === 0) return null;

  // Segments nur für bekannte Buckets — unbekannte Backend-Keys gehen in
  // einen „andere"-Rest, damit die Bar 100% erreicht.
  const bekannt = STATUS_BUCKETS.map((b) => ({
    ...b,
    count: verteilung[b.key] ?? 0,
  }));
  const bekanntSumme = bekannt.reduce((a, b) => a + b.count, 0);
  const rest = total - bekanntSumme;
  const segments = [
    ...bekannt.filter((b) => b.count > 0),
    ...(rest > 0
      ? [{ key: "__rest__", label: "Andere", swatch: "bg-gray-300", count: rest }]
      : []),
  ];

  return (
    <div className="mt-4">
      <div
        className="flex h-2 w-full overflow-hidden rounded-full bg-gray-100"
        role="img"
        aria-label="Status-Verteilung"
      >
        {segments.map((seg) => (
          <div
            key={seg.key}
            className={seg.swatch}
            style={{ width: `${(seg.count / total) * 100}%` }}
            title={`${seg.label}: ${seg.count}`}
          />
        ))}
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-600">
        {segments.map((seg) => (
          <li key={seg.key} className="inline-flex items-center gap-1.5">
            <span
              className={`inline-block h-2 w-2 rounded-full ${seg.swatch}`}
              aria-hidden
            />
            <span>
              {seg.label}: <span className="font-medium text-gray-800">{seg.count}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
