"use client";

import { useEffect, useState } from "react";

/**
 * useDebounce — gibt `value` erst nach `delayMs` Ruhe zurueck.
 *
 * Typisches Muster fuer "Tipp-Pause"-Trigger: ein State, der bei jedem
 * Tastendruck wechselt, soll erst dann ein Side-Effect (Backend-Call)
 * ausloesen, wenn der User kurz pausiert.
 *
 * Bewusst minimal: kein leading-edge, kein cancel-Handle — der Hauptfall
 * (Tiptap-Editor → Preview-Render alle 2 s) braucht das nicht. Bei
 * Unmount/Re-Render wird der pending Timer korrekt aufgeraeumt.
 */
export function useDebounce<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState<T>(value);

  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(id);
  }, [value, delayMs]);

  return debounced;
}
