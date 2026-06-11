"use client";

/**
 * MappeTopBar — Hero-Bar fuer /cockpit/mappe.
 *
 * Layout (vom Mockup `cockpit-mappe.astro` 1:1 uebernommen):
 *   [Titel + Pfad]  [Fortschrittsring + Stats]  [Snapshot] [Freeze] [Export]
 *
 * Die Komponente ist absichtlich "dumb" — sie ruft Callbacks nach oben,
 * damit die Page entscheidet, was bei Snapshot/Freeze/Export passiert.
 */

import { Button } from "@/components/ui";
import { MappeProgressRing } from "./MappeProgressRing";
import { TRACK_EVENTS, track } from "@/lib/track";

interface MappeTopBarProps {
  title: string;
  subtitle?: string;
  /** 0..1 */
  progress: number;
  itemsTotal: number;
  itemsDone: number;
  onSnapshot?: () => void;
  onFreeze?: () => void;
  onExport?: () => void;
  busy?: boolean;
}

export function MappeTopBar({
  title,
  subtitle,
  progress,
  itemsTotal,
  itemsDone,
  onSnapshot,
  onFreeze,
  onExport,
  busy,
}: MappeTopBarProps) {
  const percent = Math.round(Math.max(0, Math.min(1, progress)) * 100);

  return (
    <div className="flex flex-wrap items-center gap-4 rounded-xl border border-petrol-200 bg-white px-5 py-4 shadow-sm">
      {/* Titel + Pfad */}
      <div className="min-w-[240px] flex-1">
        <div className="text-[11px] uppercase tracking-wider text-gray-500">
          Mappe
        </div>
        <div className="text-lg font-semibold leading-tight text-petrol-700">
          {title}
        </div>
        {subtitle && (
          <div className="mt-0.5 text-xs text-gray-500">{subtitle}</div>
        )}
      </div>

      {/* Fortschrittsring + Stats */}
      <div className="flex items-center gap-2.5">
        <MappeProgressRing value={progress} />
        <div>
          <div className="text-sm font-semibold text-petrol-700">
            {percent} % vollständig
          </div>
          <div className="text-[11px] text-gray-500">
            {itemsDone} von {itemsTotal} Pflicht-Slots belegt
          </div>
        </div>
      </div>

      {/* Action-Buttons */}
      <div className="flex flex-wrap items-center gap-2">
        <span data-tour="snapshot-btn" className="inline-flex">
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              // Conversion-Event: gemessen wird der BUTTON-Klick, nicht der
              // Server-Erfolg — das misst die Intention, was fuer Funnel-
              // Tracking aussagekraeftiger ist als das Endergebnis.
              track(TRACK_EVENTS.MAPPE_SNAPSHOT_CREATED);
              onSnapshot?.();
            }}
            disabled={busy}
            aria-label="Snapshot erstellen"
          >
            Snapshot erstellen
          </Button>
        </span>
        <Button
          variant="secondary"
          size="sm"
          onClick={onFreeze}
          disabled={busy}
          aria-label="Vor MD-Prüfung einfrieren"
          className="border-orange-300 bg-orange-50 text-orange-800 hover:bg-orange-100"
        >
          Vor MD-Prüfung einfrieren
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={onExport}
          disabled={busy}
          aria-label="Export ZIP"
          className="border border-petrol-200 text-petrol-700"
        >
          Export ZIP
        </Button>
      </div>
    </div>
  );
}
