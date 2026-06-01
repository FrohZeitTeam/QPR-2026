"use client";

/**
 * ViewSwitch — Grid/Liste-Toggle als segmented control.
 *
 * Aktiver Mode bekommt weissen Hintergrund + Schatten, inaktiver bleibt
 * transparent. Icons sind inline-SVG, kein extra Icon-Lib-Import.
 */

export type AtlasView = "grid" | "list";

interface ViewSwitchProps {
  view: AtlasView;
  onChange: (next: AtlasView) => void;
}

function GridIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
      <rect x="0" y="0" width="6" height="6" rx="1" fill="currentColor" />
      <rect x="8" y="0" width="6" height="6" rx="1" fill="currentColor" />
      <rect x="0" y="8" width="6" height="6" rx="1" fill="currentColor" />
      <rect x="8" y="8" width="6" height="6" rx="1" fill="currentColor" />
    </svg>
  );
}

function ListIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
      <rect x="0" y="1" width="14" height="2" rx="1" fill="currentColor" />
      <rect x="0" y="6" width="14" height="2" rx="1" fill="currentColor" />
      <rect x="0" y="11" width="14" height="2" rx="1" fill="currentColor" />
    </svg>
  );
}

export function ViewSwitch({ view, onChange }: ViewSwitchProps) {
  return (
    <div
      role="group"
      aria-label="Ansicht"
      className="inline-flex rounded-md border border-petrol-100 bg-petrol-50/40 p-0.5"
    >
      <button
        type="button"
        onClick={() => onChange("grid")}
        aria-pressed={view === "grid"}
        title="Grid-Ansicht"
        className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition-colors ${
          view === "grid"
            ? "bg-white text-petrol-800 shadow-sm"
            : "text-gray-500 hover:text-petrol-700"
        }`}
      >
        <GridIcon />
        Grid
      </button>
      <button
        type="button"
        onClick={() => onChange("list")}
        aria-pressed={view === "list"}
        title="Listen-Ansicht"
        className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition-colors ${
          view === "list"
            ? "bg-white text-petrol-800 shadow-sm"
            : "text-gray-500 hover:text-petrol-700"
        }`}
      >
        <ListIcon />
        Liste
      </button>
    </div>
  );
}
