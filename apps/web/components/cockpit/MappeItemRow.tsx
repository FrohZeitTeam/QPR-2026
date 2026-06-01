"use client";

/**
 * MappeItemRow — visuelle Item-Zeile im Mappen-Editor.
 *
 * Folgt dem Mockup `cockpit-mappe.astro`:
 *   - Linker Tier-Stripe (A=rot / B=orange / C=grau) als 4px Border-Left.
 *   - Grosser Drag-Handle ⋮⋮ ganz links.
 *   - Pin-Star (★/☆), Code-Pill, Titel, Reifegrad-Badge, "! pruefen" optional.
 *   - Quelle als italic small-line.
 *   - Status-Ampel (12x12px farbiges Quadrat) + Label.
 *   - Templates-Counter (mit Badge-Zahl).
 *   - Pin/Hide-Buttons rechts.
 *
 * Reine Praesentations-Komponente — kein eigenes Fetching.
 */

import { cn } from "@/lib/cn";

export type Reifegrad = "freigegeben" | "review" | "entwurf";
export type StatusAmpel = "erfuellt" | "in-arbeit" | "klaerung";
export type Tier = "A" | "B" | "C";

interface MappeItemRowProps {
  code: string;
  title: string;
  source?: string;
  reifegrad: Reifegrad;
  status: StatusAmpel;
  statusLabel: string;
  templates: number;
  tier: Tier;
  pinned: boolean;
  onTogglePin: () => void;
  onHide: () => void;
  dragHandleProps?: React.HTMLAttributes<HTMLButtonElement>;
}

const reifegradTone: Record<Reifegrad, string> = {
  freigegeben: "bg-petrol-50 text-petrol-700 border-petrol-200",
  review: "bg-orange-50 text-orange-700 border-orange-200",
  entwurf: "bg-gray-100 text-gray-600 border-gray-200",
};
const reifegradLabel: Record<Reifegrad, string> = {
  freigegeben: "Freigegeben",
  review: "In Review",
  entwurf: "Entwurf",
};
const statusColor: Record<StatusAmpel, string> = {
  erfuellt: "#1E8449",
  "in-arbeit": "#2E8B9A",
  klaerung: "#F39C12",
};
const tierColor: Record<Tier, string> = {
  A: "#C0392B",
  B: "#F39C12",
  C: "#BDC3C7",
};

export function MappeItemRow({
  code,
  title,
  source,
  reifegrad,
  status,
  statusLabel,
  templates,
  tier,
  pinned,
  onTogglePin,
  onHide,
  dragHandleProps,
}: MappeItemRowProps) {
  return (
    <div
      className="relative flex items-center gap-3 rounded-lg border border-gray-200 bg-white px-4 py-3.5"
      style={{ borderLeft: `4px solid ${tierColor[tier]}` }}
    >
      {/* Drag-Handle */}
      <button
        type="button"
        aria-label="Ziehen zum Sortieren"
        title="Ziehen zum Sortieren"
        className="cursor-grab select-none text-gray-300 active:cursor-grabbing"
        style={{ fontSize: 18, lineHeight: 1, letterSpacing: -2 }}
        {...dragHandleProps}
      >
        ⋮⋮
      </button>

      {/* Pin-Star */}
      <button
        type="button"
        onClick={onTogglePin}
        aria-label={pinned ? "Pin entfernen" : "Anpinnen"}
        title={pinned ? "Pin entfernen" : "Anpinnen"}
        className={cn(
          "text-base leading-none",
          pinned ? "text-orange-400" : "text-gray-300 hover:text-orange-400",
        )}
      >
        {pinned ? "★" : "☆"}
      </button>

      {/* Mittlerer Block */}
      <div className="min-w-0 flex-1">
        <div className="mb-1 flex flex-wrap items-center gap-2">
          <span className="rounded bg-gray-50 px-1.5 py-0.5 font-mono text-[11px] text-gray-500">
            {code}
          </span>
          <strong className="text-sm text-petrol-700">{title}</strong>
          <span
            className={cn(
              "rounded-full border px-2 py-0.5 text-[11px] font-medium",
              reifegradTone[reifegrad],
            )}
          >
            {reifegradLabel[reifegrad]}
          </span>
          {reifegrad === "review" && (
            <span
              title="In Review — noch nicht juristisch geprueft"
              className="inline-flex items-center gap-1 rounded-full border border-orange-300 bg-orange-50 px-2 py-0.5 text-[11px] text-orange-700"
            >
              ! pruefen
            </span>
          )}
        </div>
        {source && (
          <div className="truncate text-xs italic text-gray-500">{source} ✓</div>
        )}
      </div>

      {/* Status-Ampel */}
      <div className="flex shrink-0 items-center gap-1.5 whitespace-nowrap text-xs text-gray-700">
        <span
          aria-hidden="true"
          className="inline-block h-3 w-3 rounded-sm"
          style={{ background: statusColor[status] }}
        />
        {statusLabel}
      </div>

      {/* Templates-Counter */}
      <div
        title={`${templates} Vorlage(n) verfuegbar`}
        className="inline-flex shrink-0 items-center gap-1 text-sm text-gray-500"
      >
        <span aria-hidden="true">✉</span>
        <span className="rounded-full bg-petrol-600 px-1.5 py-0.5 text-[10px] font-semibold text-white">
          {templates}
        </span>
      </div>

      {/* Pin/Hide */}
      <button
        type="button"
        onClick={onTogglePin}
        aria-label={pinned ? "Pin loesen" : "Anpinnen"}
        className="shrink-0 p-1 text-gray-500 hover:text-petrol-700"
      >
        📌
      </button>
      <button
        type="button"
        onClick={onHide}
        aria-label="ausblenden"
        className="shrink-0 p-1 text-gray-500 hover:text-petrol-700"
      >
        👁
      </button>
    </div>
  );
}
