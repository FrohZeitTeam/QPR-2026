"use client";

/**
 * InlinePflichtCard — Pflicht-Card im Chat-Stream.
 *
 * Wird vom ChatWindow gerendert, wenn der Assistant-Text eine Atlas-Pflicht-ID
 * zitiert (siehe Regex in ChatWindow). Die Karte zeigt:
 *
 *   - Tier-Stripe links (rot/orange/gelb)
 *   - ID-Pill (monospace), Reifegrad-Badge, Disclaimer-Pill bei Entwurf
 *   - Titel
 *   - Quelle-Zeile kursiv (Gesetz, §, Abrufdatum)
 *   - Sanktion-Block (OWi/Bussgeld)
 *   - "Details ansehen"-Link, der den PflichtDetail-Drawer im Parent oeffnet
 *
 * Async-States:
 *   - loading=true: Skeleton-Card mit ID + Spinner
 *   - error: rote Fehler-Box mit ID + Fehlertext
 *   - geladen: volle Card
 *
 * Reifegrad bestimmt sich pragmatisch aus dem Atlas-Detail:
 *   - hat sanktion + quelle.lokal_kopie  → "FREIGEGEBEN"
 *   - hat sanktion ODER quelle           → "IN REVIEW"
 *   - sonst                              → "ENTWURF" (gedimmt + Disclaimer-Pill)
 *
 * Der echte Reifegrad lebt nicht im PflichtDetail-Schema — wir bilden ihn
 * heuristisch ab, bis Atlas einen expliziten `reifegrad`-Feld liefert.
 */

import { Badge, Spinner } from "@/components/ui";
import type { PflichtDetail, PflichtTier } from "@/hooks/useAtlasPflichten";
import { cn } from "@/lib/cn";

type Reifegrad = "freigegeben" | "review" | "entwurf";

interface InlinePflichtCardProps {
  /** Atlas-ID, z.B. "asr-a22-brandschutzhelfer" oder "P-051" */
  pflichtId: string;
  /** geladenes PflichtDetail (null waehrend Loading) */
  detail: PflichtDetail | null;
  loading?: boolean;
  error?: string | null;
  /** Drawer oeffnen — Parent reagiert mit setSelectedId(pflicht_id) */
  onOpen?: (pflichtId: string) => void;
}

const TIER_STRIPE: Record<"A" | "B" | "C", string> = {
  A: "border-l-red-600",
  B: "border-l-orange-500",
  C: "border-l-yellow-500",
};

const TIER_FALLBACK = "border-l-gray-300";

function deriveReifegrad(detail: PflichtDetail): Reifegrad {
  const hasSanktion = detail.sanktion !== null;
  const hasQuelle = !!detail.quelle?.gesetz;
  const hasKopie = !!detail.quelle?.lokal_kopie;
  if (hasSanktion && hasQuelle && hasKopie) return "freigegeben";
  if (hasSanktion || hasQuelle) return "review";
  return "entwurf";
}

function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "";
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

function fmtEur(n: number): string {
  try {
    return new Intl.NumberFormat("de-DE", {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
    }).format(n);
  } catch {
    return `${n} EUR`;
  }
}

function tierStripe(tier: PflichtTier): string {
  if (tier === null) return TIER_FALLBACK;
  return TIER_STRIPE[tier];
}

function ReifegradBadge({ reifegrad }: { reifegrad: Reifegrad }) {
  if (reifegrad === "freigegeben") {
    return <Badge tone="green">Freigegeben</Badge>;
  }
  if (reifegrad === "review") {
    return <Badge tone="orange">In Review</Badge>;
  }
  return <Badge tone="gray">Entwurf</Badge>;
}

function DisclaimerPill() {
  return (
    <Badge tone="orange" className="border-amber-400">
      <span title="Entwurfsstatus — bitte zusaetzlich pruefen">! Entwurf-Hinweis</span>
    </Badge>
  );
}

export function InlinePflichtCard({
  pflichtId,
  detail,
  loading = false,
  error = null,
  onOpen,
}: InlinePflichtCardProps) {
  // ─── Loading-State ─────────────────────────────────────────────
  if (loading || (!detail && !error)) {
    return (
      <div
        className={cn(
          "rounded-lg border border-gray-200 border-l-4 border-l-gray-300",
          "bg-white px-4 py-3",
        )}
      >
        <div className="flex items-center gap-2">
          <Spinner size={14} />
          <code className="text-[11px] text-gray-500">{pflichtId}</code>
          <span className="text-xs text-gray-500">wird geladen …</span>
        </div>
      </div>
    );
  }

  // ─── Error-State ───────────────────────────────────────────────
  if (error) {
    return (
      <div
        className={cn(
          "rounded-lg border border-red-200 border-l-4 border-l-red-500",
          "bg-red-50 px-4 py-3",
        )}
      >
        <code className="text-[11px] text-red-700">{pflichtId}</code>
        <p className="mt-1 text-xs text-red-700">{error}</p>
      </div>
    );
  }

  if (!detail) return null;

  const reifegrad = deriveReifegrad(detail);
  const isEntwurf = reifegrad === "entwurf";
  const stripe = tierStripe(detail.tier);

  return (
    <div
      data-tour="inline-pflicht-card"
      className={cn(
        "group rounded-lg border border-gray-200 border-l-4 bg-white p-4 transition-all",
        "hover:border-petrol-300 hover:shadow-md",
        stripe,
        isEntwurf && "opacity-80 bg-gray-50",
      )}
    >
      {/* Header-Zeile: ID-Pill, Reifegrad, Disclaimer-Pill */}
      <div className="mb-2 flex flex-wrap items-center gap-1.5">
        <code className="rounded-md bg-gray-100 px-1.5 py-0.5 font-mono text-[10px] text-gray-500">
          {detail.id}
        </code>
        <ReifegradBadge reifegrad={reifegrad} />
        {isEntwurf && <DisclaimerPill />}
      </div>

      {/* Titel */}
      <h4
        className={cn(
          "text-sm font-semibold leading-snug",
          isEntwurf ? "text-gray-700" : "text-petrol-900",
        )}
      >
        {detail.titel}
      </h4>

      {/* Quelle-Zeile (kursiv) */}
      {detail.quelle && (
        <p className="mt-1 text-[11px] italic text-gray-600">
          {detail.quelle.gesetz}
          {detail.quelle.paragraph ? ` · ${detail.quelle.paragraph}` : ""}
          {detail.quelle.abgerufen
            ? ` · abgerufen ${fmtDate(detail.quelle.abgerufen)}`
            : ""}
          {detail.quelle.lokal_kopie ? " · lokale Kopie" : ""}
        </p>
      )}

      {/* Cross-Link Readiness (Phase A): Sub-Zeile, falls Mapping gepflegt.
          Jeder Eintrag verlinkt in den Readiness-Wizard auf den passenden QB. */}
      {detail.readiness_qb_refs && detail.readiness_qb_refs.length > 0 && (
        <p className="mt-1.5 flex flex-wrap items-center gap-1 text-[11px] text-petrol-700">
          <span className="text-gray-500">Im Readiness-Check:</span>
          {detail.readiness_qb_refs.map((qb) => (
            <a
              key={qb}
              href={`/readiness/aspect/${encodeURIComponent(qb)}`}
              className="inline-flex items-center rounded border border-petrol-200 bg-petrol-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-petrol-700 hover:bg-petrol-100"
              title={`Im Readiness-Wizard QB ${qb} oeffnen`}
            >
              QB {qb}
            </a>
          ))}
        </p>
      )}

      {/* Sanktion */}
      {detail.sanktion && (
        <div className="mt-3 rounded-md border border-red-100 bg-red-50/60 px-2.5 py-2 text-xs">
          <div className="mb-0.5 text-[10px] font-semibold uppercase tracking-wide text-gray-500">
            Sanktion
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {detail.sanktion.ordnungswidrigkeit && (
              <span className="font-semibold text-red-700">Ordnungswidrigkeit</span>
            )}
            {detail.sanktion.geldbusse_bis_eur != null && (
              <span className="font-semibold text-red-700">
                Bussgeld bis {fmtEur(detail.sanktion.geldbusse_bis_eur)}
              </span>
            )}
            {detail.sanktion.freiheitsstrafe_bis_jahre != null && (
              <span className="font-semibold text-red-700">
                Freiheitsstrafe bis {detail.sanktion.freiheitsstrafe_bis_jahre} J.
              </span>
            )}
          </div>
        </div>
      )}

      {/* Footer mit Details-Link */}
      <div className="mt-3 flex items-center justify-between border-t border-dashed border-gray-200 pt-2">
        <span className="text-[11px] text-gray-500">
          {detail.pflicht?.verantwortlich?.length
            ? `Verantwortlich: ${detail.pflicht.verantwortlich.join(", ")}`
            : detail.kategorie}
        </span>
        {onOpen && (
          <button
            type="button"
            onClick={() => onOpen(detail.id)}
            className="inline-flex items-center gap-0.5 text-xs font-semibold text-petrol-700 transition-colors hover:text-petrol-900 hover:underline"
          >
            Details ansehen
            <span aria-hidden className="transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5">↗</span>
          </button>
        )}
      </div>
    </div>
  );
}

// Helper-Export fuer ChatWindow: erkennt, ob eine Detail-Antwort als
// Review-/Entwurf-Pflicht klassifiziert ist (steuert DisclaimerBanner).
export function isReviewOrEntwurf(detail: PflichtDetail): boolean {
  return deriveReifegrad(detail) !== "freigegeben";
}
