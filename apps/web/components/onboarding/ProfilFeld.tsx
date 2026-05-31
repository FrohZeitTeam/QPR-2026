/**
 * Generischer Renderer für ein Profil-Wizard-Feld (Issue #251).
 *
 * Typ:
 *   - bool         → Yes/No-Radio (mit "noch nicht beantwortet"-Empty-State)
 *   - int          → Number-Input
 *   - string       → Text-Input
 *   - enum         → Single-Select (Radio-Liste)
 *   - enum_array   → Multi-Select (Checkbox-Liste)
 *
 * Value-Resolver liest aus dem AtlasProfil je nach Pfad. onChange sendet die
 * Pfad→Wert-Map an den Wizard zum debounced save().
 */
"use client";

import { useId } from "react";
import type { ProfilFeldDef } from "@/lib/profil-fields";
import type { AtlasProfil } from "@/hooks/useAtlasProfil";

interface Props {
  feld: ProfilFeldDef;
  profil: AtlasProfil;
  /** Wurde dieser Pfad explizit beantwortet? (vs. Default) */
  beantwortet: boolean;
  onChange: (pfad: string, value: unknown) => void;
}

/** Map: Pfad → aktueller Wert im AtlasProfil. */
function readValue(feld: ProfilFeldDef, profil: AtlasProfil): unknown {
  const p = feld.feld_pfad;
  if (p === "rechtsform") return profil.rechtsform;
  if (p === "branche") return profil.branche;
  if (p === "bundesland") return profil.bundesland;
  if (p === "leistung") return profil.leistung;
  if (p === "groesse.min_beschaeftigte") return profil.groesse_min_beschaeftigte;
  if (p === "groesse.max_beschaeftigte") return profil.groesse_max_beschaeftigte;
  if (p === "groesse.min_patienten") return profil.groesse_min_patienten;
  if (p.startsWith("org.bestehende_rollen.")) {
    const sub = p.substring("org.bestehende_rollen.".length);
    return profil.org_bestehende_rollen?.[sub];
  }
  if (p.startsWith("org.")) {
    const feldname = "org_" + p.substring(4);
    return (profil as unknown as Record<string, unknown>)[feldname];
  }
  return undefined;
}

export function ProfilFeld({ feld, profil, beantwortet, onChange }: Props) {
  const value = readValue(feld, profil);
  const groupId = useId();

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-2">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1 flex-1">
          <label
            htmlFor={`${groupId}-input`}
            className="block text-sm font-medium text-gray-800"
          >
            {feld.ui_label}
          </label>
          {feld.ui_hilfe && (
            <p className="text-xs text-gray-500">{feld.ui_hilfe}</p>
          )}
        </div>
        {beantwortet ? (
          <span className="inline-flex items-center gap-1 rounded-full border border-green-200 bg-green-50 px-2 py-0.5 text-xs text-green-700 shrink-0">
            <span aria-hidden="true">✓</span>
            beantwortet
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full border border-gray-200 bg-gray-50 px-2 py-0.5 text-xs text-gray-500 shrink-0">
            <span aria-hidden="true">○</span>
            offen
          </span>
        )}
      </div>

      <div>
        {feld.typ === "bool" && (
          <div className="flex gap-3">
            <label className="inline-flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="radio"
                name={groupId}
                checked={value === true}
                onChange={() => onChange(feld.feld_pfad, true)}
                className="h-4 w-4 border-gray-300 text-cta focus:ring-cta"
              />
              Ja
            </label>
            <label className="inline-flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="radio"
                name={groupId}
                checked={value === false}
                onChange={() => onChange(feld.feld_pfad, false)}
                className="h-4 w-4 border-gray-300 text-cta focus:ring-cta"
              />
              Nein
            </label>
          </div>
        )}

        {feld.typ === "int" && (
          <input
            id={`${groupId}-input`}
            type="number"
            min={0}
            value={
              typeof value === "number" ? value : value == null ? "" : String(value)
            }
            onChange={(e) => {
              const raw = e.target.value;
              if (raw === "") {
                onChange(feld.feld_pfad, null);
              } else {
                const n = Number(raw);
                if (!Number.isNaN(n)) onChange(feld.feld_pfad, n);
              }
            }}
            className="block w-32 rounded-md border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-cta focus-visible:ring-2 focus-visible:ring-cta/40"
          />
        )}

        {feld.typ === "string" && (
          <input
            id={`${groupId}-input`}
            type="text"
            value={typeof value === "string" ? value : value == null ? "" : String(value)}
            onChange={(e) => onChange(feld.feld_pfad, e.target.value || null)}
            className="block w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-cta focus-visible:ring-2 focus-visible:ring-cta/40"
          />
        )}

        {feld.typ === "enum" && feld.werte && (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
            {feld.werte.map((w) => (
              <label
                key={w}
                className="inline-flex items-center gap-2 text-sm cursor-pointer rounded-md border border-gray-200 px-2 py-1.5 hover:bg-gray-50"
              >
                <input
                  type="radio"
                  name={groupId}
                  checked={value === w}
                  onChange={() => onChange(feld.feld_pfad, w)}
                  className="h-4 w-4 border-gray-300 text-cta focus:ring-cta"
                />
                <span className="truncate">{w}</span>
              </label>
            ))}
          </div>
        )}

        {feld.typ === "enum_array" && feld.werte && (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
            {feld.werte.map((w) => {
              const arr = Array.isArray(value) ? (value as string[]) : [];
              const checked = arr.includes(w);
              return (
                <label
                  key={w}
                  className="inline-flex items-center gap-2 text-sm cursor-pointer rounded-md border border-gray-200 px-2 py-1.5 hover:bg-gray-50"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => {
                      const next = checked
                        ? arr.filter((x) => x !== w)
                        : [...arr, w];
                      onChange(feld.feld_pfad, next);
                    }}
                    className="h-4 w-4 rounded border-gray-300 text-cta focus:ring-cta"
                  />
                  <span className="truncate">{w}</span>
                </label>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
