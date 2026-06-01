"use client";

/**
 * CustomSectionBlock — visuelle Karte fuer eigene (Custom-) Abschnitte.
 *
 * Unterschied zur Standard-Item-Row (siehe `MappeItemRow.tsx`):
 *   - Gestrichelter Petrol-Border statt durchgehender.
 *   - "EIGENER ABSCHNITT"-Pill in CTA-Petrol.
 *   - Inline-editierbarer Titel (contentEditable, Save onBlur/Enter).
 *
 * Diese Komponente ist die *visuelle* Vorlage; die State-Maschine und
 * API-Calls leben weiterhin im `MappenEditor` — diese Karte wird von der
 * Mappe-Page nur fuer Read-only-Vorschau verwendet, oder kann optional
 * vom Editor angesteuert werden, sobald migriert.
 */

import { useCallback, useRef, useState } from "react";

interface CustomSectionBlockProps {
  titel: string;
  beschreibung: string;
  onSaveTitle?: (next: string) => void;
  dragHandleProps?: React.HTMLAttributes<HTMLButtonElement>;
}

export function CustomSectionBlock({
  titel,
  beschreibung,
  onSaveTitle,
  dragHandleProps,
}: CustomSectionBlockProps) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(titel);
  const inputRef = useRef<HTMLInputElement>(null);

  const commit = useCallback(() => {
    const trimmed = draft.trim();
    if (trimmed && trimmed !== titel) {
      onSaveTitle?.(trimmed);
    } else {
      setDraft(titel);
    }
    setEditing(false);
  }, [draft, titel, onSaveTitle]);

  return (
    <div className="relative mb-2.5 rounded-lg border border-dashed border-petrol-400 bg-gray-50 px-4 py-3.5 pl-11">
      <button
        type="button"
        aria-label="Ziehen zum Sortieren"
        className="absolute left-3.5 top-4 cursor-grab select-none text-gray-300 active:cursor-grabbing"
        style={{ fontSize: 14, lineHeight: 1, letterSpacing: -2 }}
        {...dragHandleProps}
      >
        ⋮⋮
      </button>

      <div className="mb-1 flex flex-wrap items-center gap-2">
        <span className="rounded-full bg-petrol-600 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-white">
          Eigener Abschnitt
        </span>
        {editing ? (
          <input
            ref={inputRef}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onBlur={commit}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                commit();
              } else if (e.key === "Escape") {
                setDraft(titel);
                setEditing(false);
              }
            }}
            autoFocus
            className="rounded border border-petrol-300 bg-white px-1.5 py-0.5 text-sm font-semibold text-petrol-700 focus:outline-none focus:ring-2 focus:ring-petrol-300"
          />
        ) : (
          <button
            type="button"
            onDoubleClick={() => {
              setDraft(titel);
              setEditing(true);
            }}
            className="text-sm font-semibold text-petrol-700"
            title="Doppelklick zum Bearbeiten"
          >
            {titel}
          </button>
        )}
        {!editing && (
          <span className="text-xs text-gray-400">
            (Doppelklick zum Bearbeiten)
          </span>
        )}
      </div>

      <div className="text-sm leading-relaxed text-gray-700">{beschreibung}</div>
    </div>
  );
}
