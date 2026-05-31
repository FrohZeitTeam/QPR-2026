"use client";

/**
 * VariableSelector — Slash-Command-Dropdown (`/`) zum Einfuegen eines
 * Variablen-Chips (Issue #265).
 *
 * Bewusst Editor-agnostisch: nimmt einen `onInsert(key)`-Callback entgegen,
 * damit der TiptapEditor-Container das tatsaechliche `chain().insertContent()`
 * macht. So bleibt der Selector ohne Tiptap-Runtime testbar.
 */

import { useEffect, useMemo, useRef, useState } from "react";

import {
  VARIABLE_LABELS,
  VARIABLE_WHITELIST,
  type VariableKey,
} from "@/lib/document-variables";

export interface VariableSelectorProps {
  open: boolean;
  /** Vom Editor gemeldete Caret-Position (Viewport-Koordinaten). */
  anchor?: { top: number; left: number };
  /** Aktueller Filter-Text nach dem `/` (z.B. "org"). */
  query?: string;
  onInsert: (key: VariableKey) => void;
  onClose: () => void;
}

export function VariableSelector({
  open,
  anchor,
  query = "",
  onInsert,
  onClose,
}: VariableSelectorProps) {
  const listRef = useRef<HTMLUListElement>(null);
  const [active, setActive] = useState(0);

  const items = useMemo<VariableKey[]>(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [...VARIABLE_WHITELIST];
    return VARIABLE_WHITELIST.filter(
      (k) =>
        k.toLowerCase().includes(q) ||
        VARIABLE_LABELS[k].toLowerCase().includes(q),
    );
  }, [query]);

  useEffect(() => {
    setActive(0);
  }, [query, open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        ev.preventDefault();
        onClose();
        return;
      }
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        setActive((i) => (items.length === 0 ? 0 : (i + 1) % items.length));
        return;
      }
      if (ev.key === "ArrowUp") {
        ev.preventDefault();
        setActive((i) =>
          items.length === 0 ? 0 : (i - 1 + items.length) % items.length,
        );
        return;
      }
      if (ev.key === "Enter") {
        ev.preventDefault();
        const pick = items[active];
        if (pick) onInsert(pick);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, items, active, onInsert, onClose]);

  if (!open) return null;

  const style: React.CSSProperties = anchor
    ? { position: "fixed", top: anchor.top, left: anchor.left, zIndex: 50 }
    : { position: "fixed", top: 0, left: 0, zIndex: 50 };

  return (
    <div
      role="dialog"
      aria-label="Variable einfuegen"
      style={style}
      className="rounded-md border border-slate-200 bg-white shadow-lg"
    >
      <div className="px-3 py-2 text-xs text-slate-500">
        Variable einfuegen{query ? ` - "${query}"` : ""}
      </div>
      <ul ref={listRef} className="max-h-64 w-72 overflow-auto py-1">
        {items.length === 0 ? (
          <li className="px-3 py-2 text-sm text-slate-400">
            Keine passende Variable
          </li>
        ) : (
          items.map((key, i) => (
            <li key={key}>
              <button
                type="button"
                onMouseDown={(e) => {
                  // mousedown statt click: verhindert Editor-Blur vorm Insert.
                  e.preventDefault();
                  onInsert(key);
                }}
                onMouseEnter={() => setActive(i)}
                className={
                  "flex w-full flex-col items-start gap-0.5 px-3 py-2 text-left text-sm " +
                  (i === active
                    ? "bg-emerald-50 text-emerald-900"
                    : "text-slate-700 hover:bg-slate-50")
                }
              >
                <span className="font-medium">{VARIABLE_LABELS[key]}</span>
                <span className="text-xs text-slate-500">{`{{${key}}}`}</span>
              </button>
            </li>
          ))
        )}
      </ul>
    </div>
  );
}
