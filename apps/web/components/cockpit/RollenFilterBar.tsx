"use client";

/**
 * RollenFilterBar (Issue #261) — horizontale Chip-Leiste zum Filtern der
 * Pflichten-Liste nach verantwortlicher Rolle (DSB/QMB/PDL/etc.).
 *
 * Multi-Select via OR (siehe lib/rollen.ts matchesRollenFilter). Aktive Chips
 * sind petrol-Hintergrund, inaktive grau. Klick toggelt — "Alle Rollen"
 * (separater Reset-Chip links) leert die Auswahl komplett.
 *
 * Rendering bewusst overflow-x-auto: bei schmalen Viewports darf die Bar
 * scrollen statt wrappen, damit die Filter-Höhe konstant bleibt.
 */

import { ROLLE_LABELS, ROLLEN_ORDER, type RolleKey } from "@/lib/rollen";

interface RollenFilterBarProps {
  aktive: ReadonlySet<RolleKey>;
  onChange: (next: Set<RolleKey>) => void;
}

export function RollenFilterBar({ aktive, onChange }: RollenFilterBarProps) {
  const toggle = (r: RolleKey) => {
    const next = new Set(aktive);
    if (next.has(r)) next.delete(r);
    else next.add(r);
    onChange(next);
  };

  const reset = () => onChange(new Set());

  const istAktiv = aktive.size > 0;

  return (
    <div className="rounded-lg border border-gray-200 bg-white px-3 py-2">
      <div className="mb-1.5 flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wide text-gray-500">
          Rollen-Sicht
        </span>
        {istAktiv && (
          <span className="text-[11px] text-gray-400">
            {aktive.size} aktiv · zeigt Pflichten, die mindestens eine dieser
            Rollen verantwortet
          </span>
        )}
      </div>
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
        <button
          type="button"
          onClick={reset}
          aria-pressed={!istAktiv}
          title="Filter zurücksetzen — alle Pflichten anzeigen"
          className={`whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
            !istAktiv
              ? "border-petrol-600 bg-petrol-600 text-white"
              : "border-gray-200 bg-white text-gray-600 hover:bg-gray-50"
          }`}
        >
          Alle Rollen
        </button>
        {ROLLEN_ORDER.map((r) => {
          const on = aktive.has(r);
          return (
            <button
              key={r}
              type="button"
              onClick={() => toggle(r)}
              aria-pressed={on}
              title={`Pflichten anzeigen, die ${ROLLE_LABELS[r]} verantwortet`}
              className={`whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
                on
                  ? "border-petrol-600 bg-petrol-600 text-white"
                  : "border-gray-200 bg-white text-gray-700 hover:border-petrol-300 hover:bg-petrol-50"
              }`}
            >
              {ROLLE_LABELS[r]}
            </button>
          );
        })}
      </div>
    </div>
  );
}
