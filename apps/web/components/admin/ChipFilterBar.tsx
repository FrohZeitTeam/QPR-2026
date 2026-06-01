"use client";

/**
 * ChipFilterBar — Filter-Bar fuer die Research-Page.
 *
 * Drei Gruppen (Status, Kategorie, Prioritaet), pro Gruppe eine Reihe Chips.
 * Genau ein Chip pro Gruppe ist aktiv ("all" als Default).
 *
 * Bewusst eigene Komponente: die Vorgaenger-Variante mit drei <Select>s war
 * mausschwer und versteckte den aktiven Filter hinter zwei Klicks. Chips zeigen
 * den State sofort und sind on-touch besser bedienbar.
 */

import { cn } from "@/lib/cn";

export interface ChipOption {
  /** value, das ``onChange`` zurueckgibt. */
  value: string;
  /** sichtbares Label (z. B. "Offen (8)"). */
  label: string;
}

export interface ChipFilterGroup {
  /** Anzeige-Name links neben den Chips. */
  name: string;
  /** aktueller Wert. */
  value: string;
  /** Verfuegbare Optionen — wird immer mit einem "Alle"-Eintrag aufgerufen. */
  options: ChipOption[];
  /** Callback beim Klick auf einen Chip. */
  onChange: (next: string) => void;
}

interface Props {
  groups: ChipFilterGroup[];
}

export function ChipFilterBar({ groups }: Props) {
  return (
    <div className="mb-6 rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <div className="flex flex-col gap-3">
        {groups.map((g) => (
          <div key={g.name} className="flex flex-wrap items-center gap-3">
            <div className="min-w-[88px] text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              {g.name}
            </div>
            <div className="flex flex-wrap gap-1.5">
              {g.options.map((opt) => {
                const active = opt.value === g.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => g.onChange(opt.value)}
                    aria-pressed={active}
                    className={cn(
                      "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                      "focus:outline-none focus-visible:ring-2 focus-visible:ring-cta",
                      active
                        ? "border-petrol-600 bg-petrol-600 text-white hover:bg-petrol-800"
                        : "border-transparent bg-gray-100 text-gray-700 hover:border-petrol-200 hover:bg-petrol-50",
                    )}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
