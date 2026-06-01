"use client";

/**
 * StickyFilterSidebar — rechte Sticky-Sidebar im Cockpit-Atlas-Layout.
 *
 * Inhalt:
 *   - Rolle (Chip-Bar, multi-select, Reset oben rechts)
 *   - MD-QPR-Toggle (Switch: "nur MD-QPR-relevante zeigen")
 *   - Kategorie (Checkbox-Liste mit Counter)
 *   - Reset-All-Link (rot)
 *   - Compact-Stat: "N Pflichten nach Filter"
 *
 * Auf Desktop (lg:) ist die Sidebar sticky top-18, scrollt unabhaengig vom
 * Main-Content. Auf Mobile (default) flacht sie ueber den Cards aus und
 * scrollt mit der Seite — wer Filter benoetigt, scrollt einmal hoch.
 */

import { ROLLE_LABELS, ROLLEN_ORDER, type RolleKey } from "@/lib/rollen";

interface StickyFilterSidebarProps {
  /** Aktive Rollen (Multi-Select). */
  aktiveRollen: ReadonlySet<RolleKey>;
  onRollenChange: (next: Set<RolleKey>) => void;

  /** MD-QPR-only Toggle. */
  nurMd: boolean;
  onNurMdChange: (next: boolean) => void;

  /** Kategorien mit Counter und Aktiv-State. */
  kategorien: { name: string; count: number; active: boolean }[];
  onKategorieToggle: (name: string) => void;

  /** Reset ALLER Filter (Rolle, MD, Kategorie). */
  onResetAll: () => void;

  /** Anzahl der aktuell sichtbaren Pflichten (nach allen Filtern). */
  sichtbarCount: number;
}

function ToggleSwitch({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (next: boolean) => void;
  label: React.ReactNode;
}) {
  return (
    <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-gray-700">
      <span className="relative inline-flex h-4 w-[30px] items-center">
        <input
          type="checkbox"
          checked={checked}
          onChange={(e) => onChange(e.target.checked)}
          className="peer sr-only"
        />
        <span
          aria-hidden
          className="absolute inset-0 rounded-full bg-gray-300 transition-colors peer-checked:bg-petrol-700"
        />
        <span
          aria-hidden
          className="absolute left-0.5 top-0.5 h-3 w-3 rounded-full bg-white transition-transform peer-checked:translate-x-3.5"
        />
      </span>
      <span>{label}</span>
    </label>
  );
}

export function StickyFilterSidebar({
  aktiveRollen,
  onRollenChange,
  nurMd,
  onNurMdChange,
  kategorien,
  onKategorieToggle,
  onResetAll,
  sichtbarCount,
}: StickyFilterSidebarProps) {
  const toggleRolle = (r: RolleKey) => {
    const next = new Set(aktiveRollen);
    if (next.has(r)) next.delete(r);
    else next.add(r);
    onRollenChange(next);
  };

  const resetRollen = () => onRollenChange(new Set());

  return (
    <aside aria-label="Filter" className="relative">
      <div className="rounded-xl border border-petrol-100 bg-white px-4 py-4 lg:sticky lg:top-[4.5rem] lg:max-h-[calc(100vh-5rem)] lg:overflow-y-auto">
        {/* Rolle */}
        <div className="border-b border-gray-100 py-2">
          <div className="mb-2 flex items-baseline justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-petrol-800">
              Rolle
            </h4>
            {aktiveRollen.size > 0 && (
              <button
                type="button"
                onClick={resetRollen}
                className="text-[11px] text-petrol-600 hover:underline"
              >
                zurücksetzen
              </button>
            )}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {ROLLEN_ORDER.map((r) => {
              const on = aktiveRollen.has(r);
              return (
                <button
                  key={r}
                  type="button"
                  onClick={() => toggleRolle(r)}
                  aria-pressed={on}
                  className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                    on
                      ? "border-petrol-700 bg-petrol-700 text-white"
                      : "border-petrol-100 bg-petrol-50/60 text-gray-600 hover:bg-petrol-50 hover:text-petrol-700"
                  }`}
                >
                  {ROLLE_LABELS[r]}
                </button>
              );
            })}
          </div>
        </div>

        {/* MD-QPR-Toggle */}
        <div className="border-b border-gray-100 py-3">
          <ToggleSwitch
            checked={nurMd}
            onChange={onNurMdChange}
            label={
              <>
                Nur <strong className="font-semibold">MD-QPR</strong>-relevante
              </>
            }
          />
        </div>

        {/* Kategorie */}
        <div className="border-b border-gray-100 py-3">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-petrol-800">
            Kategorie
          </h4>
          {kategorien.length === 0 ? (
            <p className="text-xs text-gray-400">Keine Kategorien geladen.</p>
          ) : (
            <ul className="flex flex-col gap-1.5">
              {kategorien.map((k) => (
                <li key={k.name}>
                  <label className="flex cursor-pointer items-center gap-2 text-sm text-gray-700">
                    <input
                      type="checkbox"
                      checked={k.active}
                      onChange={() => onKategorieToggle(k.name)}
                      className="h-4 w-4 rounded border-gray-300 text-petrol-700 focus:ring-petrol-600"
                    />
                    <span className="truncate">{k.name}</span>
                    <span className="ml-auto text-xs text-gray-400">
                      {k.count}
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Reset-All */}
        <div className="py-3">
          <button
            type="button"
            onClick={onResetAll}
            className="text-sm font-medium text-red-700 hover:underline"
          >
            Alle Filter zurücksetzen
          </button>
        </div>

        {/* Compact-Stat */}
        <div className="mt-2 rounded-lg bg-petrol-50/60 px-3 py-3 text-center">
          <div className="text-2xl font-bold leading-none text-petrol-800">
            {sichtbarCount}
          </div>
          <div className="mt-1 text-xs text-gray-600">
            Pflichten nach Filter
          </div>
        </div>
      </div>
    </aside>
  );
}
