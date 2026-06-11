"use client";

/**
 * DetailHeader — Pflicht-Drawer-Kopf laut Mockup /mockups/pflicht-detail-drawer.
 *
 * Layout:
 *   - ID-Pill (monospace, petrol-Box)
 *   - Reifegrad-Badge (gross, mit Punkt + Outline):
 *       FREIGEGEBEN  → gruene Pill
 *       IN REVIEW    → amber/yellow Pill mit Pulse-Animation
 *       ENTWURF      → graue Pill + roter "Atlas-Entwurf"-Disclaimer-Pill nebenan
 *   - "geprueft am … durch …"-Notiz kursiv
 *   - grosser Titel (Petrol-900)
 *   - Tier · Kategorie · Status · Frequenz-Meta-Zeile
 *
 * Reifegrad ist eine UI-Ableitung — solange das Atlas-Schema noch kein
 * `reifegrad`-Feld auf PflichtDetail hat, leiten wir aus `status_quelle`
 * + Recherche-Notiz-Vorhandensein einen Default ab. Sobald das Backend
 * ein echtes Reifegrad-Feld liefert, hier umstellen.
 */

import type { PflichtMitStatus } from "@/hooks/useAtlasPflichten";
import { Badge } from "@/components/ui";
import { TierBadge } from "../TierBadge";

export type Reifegrad = "freigegeben" | "in-review" | "entwurf";

interface DetailHeaderProps {
  pflicht: PflichtMitStatus;
  /**
   * Reifegrad des Atlas-Eintrags (R&D-Lifecycle, NICHT der Org-Status).
   * Default: 'freigegeben' wenn ein Detail bereits geladen werden konnte —
   * bewusst optimistisch, weil Bestandsdaten alle review-finalisiert sind.
   */
  reifegrad?: Reifegrad;
  /** ISO-Datum der letzten Pruefung, fuer die "geprueft am"-Notiz. */
  gepruefteAm?: string | null;
  /** Pruefer-Name/-Kuerzel — wenn null, wird die Notiz weggelassen. */
  gepruefteDurch?: string | null;
  /** Redaktions-Ansicht (Admin): zeigt Slug-ID + FREIGEGEBEN-Badge. */
  adminView?: boolean;
  onClose: () => void;
}

function fmtDateShort(iso: string | null | undefined): string | null {
  if (!iso) return null;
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

function ReifegradBadge({ grad }: { grad: Reifegrad }) {
  if (grad === "freigegeben") {
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full border-[1.5px] border-green-600 bg-green-50 px-3 py-0.5 text-xs font-bold uppercase tracking-wider text-green-700"
        title="Atlas-Eintrag freigegeben — Original-Quelle verifiziert."
      >
        <span className="h-2 w-2 rounded-full bg-green-600" aria-hidden />
        Freigegeben
      </span>
    );
  }
  if (grad === "in-review") {
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full border-[1.5px] border-amber-500 bg-amber-50 px-3 py-0.5 text-xs font-bold uppercase tracking-wider text-amber-700"
        title="Atlas-Eintrag in R&D-Review — Inhalte können sich noch ändern."
      >
        <span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" aria-hidden />
        In Review
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-2">
      <span
        className="inline-flex items-center gap-1.5 rounded-full border-[1.5px] border-gray-400 bg-gray-100 px-3 py-0.5 text-xs font-bold uppercase tracking-wider text-gray-600"
        title="Atlas-Entwurf — noch nicht juristisch verifiziert."
      >
        <span className="h-2 w-2 rounded-full bg-gray-400" aria-hidden />
        Entwurf
      </span>
      <span className="inline-flex items-center rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-red-700">
        nicht freigegeben
      </span>
    </span>
  );
}

/** Kategorie-Slug („erste-hilfe") → lesbares Label („Erste Hilfe"). */
function kategorieLabel(slug: string): string {
  return slug
    .split("-")
    .map((w) => (w ? w[0].toUpperCase() + w.slice(1) : w))
    .join(" ");
}

export function DetailHeader({
  pflicht,
  reifegrad = "freigegeben",
  gepruefteAm,
  gepruefteDurch,
  adminView = false,
  onClose,
}: DetailHeaderProps) {
  const datum = fmtDateShort(gepruefteAm ?? null);
  return (
    <header className="sticky top-0 z-10 border-b border-gray-200 bg-white px-6 pb-4 pt-6">
      <button
        type="button"
        onClick={onClose}
        aria-label="Drawer schließen"
        className="absolute right-4 top-4 grid h-9 w-9 place-items-center rounded-md border border-gray-200 bg-white text-gray-500 hover:bg-gray-50"
      >
        <svg
          aria-hidden
          className="h-4 w-4"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M6 18L18 6M6 6l12 12"
          />
        </svg>
      </button>

      {/* Slug-ID + „FREIGEGEBEN" sind Redaktions-Infos (nur Admin) — der
          Prüf-Stempel und Review-/Entwurfs-Warnungen bleiben für alle. */}
      <div className="mb-3 flex flex-wrap items-center gap-3 pr-12">
        {adminView && (
          <span className="rounded-md border border-petrol-100 bg-petrol-50 px-2.5 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider text-petrol-700">
            {pflicht.id}
          </span>
        )}
        {(adminView || reifegrad !== "freigegeben") && (
          <ReifegradBadge grad={reifegrad} />
        )}
        {datum && (
          <span className="text-xs italic text-gray-500">
            Juristisch geprüft {datum}
            {gepruefteDurch ? ` durch ${gepruefteDurch}` : ""}
          </span>
        )}
      </div>

      <h2
        id="pflicht-detail-titel"
        className="pr-12 text-[1.375rem] font-bold leading-tight tracking-tight text-petrol-800"
      >
        {pflicht.titel}
      </h2>

      {/* Status lebt prominent in der EmpfehlungsKarte direkt darunter —
          hier nur noch die ruhigen Einordnungs-Chips. */}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-gray-600">
        <TierBadge tier={pflicht.tier} />
        <Badge tone="gray">{kategorieLabel(pflicht.kategorie)}</Badge>
      </div>
    </header>
  );
}
