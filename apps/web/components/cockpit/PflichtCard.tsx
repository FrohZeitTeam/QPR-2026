"use client";

/**
 * PflichtCard (Issue #257) — eine einzelne Pflicht als Karte oder Listenzeile.
 *
 * Pin-Toggle steckt im Header. Die Pin-Logik selbst lebt in PflichtenDashboard
 * (localStorage, org-scoped) — die Card kennt nur `pinned` + onTogglePin.
 */

import { Badge } from "@/components/ui";
import type { PflichtMitStatus } from "@/hooks/useAtlasPflichten";
import { ROLLE_LABELS, isKnownRolle } from "@/lib/rollen";
import { StatusBadge } from "./StatusBadge";
import { TierBadge } from "./TierBadge";

/**
 * Verantwortlich-Rollen kompakt als " · "-Liste (z.B. "PDL · QMB").
 * Unbekannte Werte (zukünftige YAML-Erweiterung) werden tolerant
 * weitergereicht — sonst würde eine YAML-Änderung die Karte stumm leer machen.
 */
function rollenKurztext(rollen: string[]): string {
  if (rollen.length === 0) return "";
  return rollen
    .map((r) => (isKnownRolle(r) ? ROLLE_LABELS[r] : r))
    .join(" · ");
}

interface PflichtCardProps {
  pflicht: PflichtMitStatus;
  pinned: boolean;
  onTogglePin: () => void;
  onOpen: () => void;
  /** Listen- oder Karten-Layout */
  variant?: "card" | "row";
}

function PinButton({
  pinned,
  onTogglePin,
}: {
  pinned: boolean;
  onTogglePin: () => void;
}) {
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        onTogglePin();
      }}
      title={pinned ? "Pin entfernen" : "An Cockpit pinnen"}
      aria-pressed={pinned}
      className={`grid h-8 w-8 place-items-center rounded-md border transition-colors ${
        pinned
          ? "border-amber-300 bg-amber-50 text-amber-700"
          : "border-gray-200 bg-white text-gray-400 hover:border-gray-300 hover:text-gray-600"
      }`}
    >
      <svg
        aria-hidden
        className="h-4 w-4"
        viewBox="0 0 20 20"
        fill={pinned ? "currentColor" : "none"}
        stroke="currentColor"
        strokeWidth={1.5}
      >
        <path d="M10 2v3l3 3v3H7v-3l3-3V2z" strokeLinejoin="round" />
        <path d="M10 11v6" strokeLinecap="round" />
      </svg>
    </button>
  );
}

export function PflichtCard({
  pflicht,
  pinned,
  onTogglePin,
  onOpen,
  variant = "card",
}: PflichtCardProps) {
  const showProfilHinweis = pflicht.profil_unvollstaendig;
  const rollenText = rollenKurztext(pflicht.verantwortlich);

  if (variant === "row") {
    return (
      <div
        className="flex items-center gap-3 rounded-lg border border-gray-200 bg-white px-3 py-2.5 transition-colors hover:border-petrol-300 hover:shadow-sm cursor-pointer"
        onClick={onOpen}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            onOpen();
          }
        }}
      >
        <PinButton pinned={pinned} onTogglePin={onTogglePin} />
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-gray-900">
            {pflicht.titel}
          </p>
          <p className="truncate text-xs text-gray-500">
            {pflicht.kategorie}
            {rollenText && (
              <>
                <span className="mx-1.5 text-gray-300">·</span>
                <span className="text-gray-400">{rollenText}</span>
              </>
            )}
          </p>
        </div>
        <TierBadge tier={pflicht.tier} />
        <StatusBadge status={pflicht.status} />
      </div>
    );
  }

  return (
    <div
      className="flex flex-col gap-3 rounded-xl border border-gray-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md cursor-pointer"
      onClick={onOpen}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onOpen();
        }
      }}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="mb-1 flex flex-wrap items-center gap-1.5">
            <TierBadge tier={pflicht.tier} />
            <Badge tone="gray">{pflicht.kategorie}</Badge>
          </div>
          <h3 className="text-sm font-semibold text-petrol-800 line-clamp-2">
            {pflicht.titel}
          </h3>
        </div>
        <PinButton pinned={pinned} onTogglePin={onTogglePin} />
      </div>

      <div className="flex items-center justify-between gap-2">
        <StatusBadge status={pflicht.status} />
        {pflicht.status_quelle === "inferenz" && (
          <span className="text-[10px] uppercase tracking-wide text-gray-400">
            auto
          </span>
        )}
        {pflicht.status_quelle === "manuell" && (
          <span className="text-[10px] uppercase tracking-wide text-gray-500">
            manuell
          </span>
        )}
      </div>

      {showProfilHinweis && (
        <p className="text-[11px] text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1">
          Profilangabe fehlt — bitte ergänzen für genauere Bewertung
        </p>
      )}

      {/* Verantwortlich-Rollen (Issue #261) — klein und grau, damit die Karte
          ihren Fokus auf Titel/Status behält. Nur rendern, wenn auch Rollen
          definiert sind (alte oder generische Pflichten haben keine). */}
      {rollenText && (
        <p
          className="truncate text-[11px] text-gray-400"
          title={`Verantwortlich: ${rollenText}`}
        >
          {rollenText}
        </p>
      )}
    </div>
  );
}
