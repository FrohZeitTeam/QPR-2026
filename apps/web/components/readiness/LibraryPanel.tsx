"use client";

/**
 * LibraryPanel — zeigt an Fragen mit Leitlinien-/Expertenstandard-Bezug die
 * relevanten Fachgrundlagen (QM-Konzept Prinzip 4): ansehen/verlinken; den
 * Nutzungsnachweis erzeugt der Nutzer über die Vorlagen-Aktion daneben.
 */

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

// item_codes mit Bibliotheks-Bezug — Union über beide Prüfteile. Das Backend
// entscheidet prüfteil-genau; das Panel versteckt sich bei leerer Antwort.
export const LIBRARY_ITEMS = new Set([
  "QB5.1.2", "QB5.2.2", "QB5.3.5",   // 1a
  "QB1.2.1", "QB1.3.1", "QB3.2.2",   // 1b
]);

export function hasLibrary(itemCode: string | null | undefined): boolean {
  return !!itemCode && LIBRARY_ITEMS.has(itemCode);
}

interface Resource {
  id: string;
  title: string;
  category: string;
  year: string;
  source: string;
  url: string;
  license: string;
}

export function LibraryPanel({ itemCode }: { itemCode: string }) {
  const [resources, setResources] = useState<Resource[]>([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    apiFetch<Resource[]>(
      `/api/generator/library?item_code=${encodeURIComponent(itemCode)}`
    )
      .then((r) => setResources(r ?? []))
      .catch(() => setResources([]));
  }, [itemCode]);

  if (resources.length === 0) return null;

  return (
    <div className="mt-2 rounded-md border border-petrol-200 bg-petrol-50/50 px-3 py-2">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between text-left"
        aria-expanded={open}
      >
        <span className="text-xs font-semibold text-petrol-800">
          Passende Fachgrundlagen ({resources.length})
        </span>
        <svg className={`h-4 w-4 text-petrol-600 transition-transform ${open ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      {open && (
        <ul className="mt-2 space-y-2">
          {resources.map((r) => (
            <li key={r.id} className="text-xs">
              <a href={r.url} target="_blank" rel="noopener noreferrer" className="font-medium text-cta hover:underline">
                {r.title}
              </a>
              <span className="text-gray-500">
                {" "}· {r.source} {r.year} · {r.license}
              </span>
            </li>
          ))}
          <li className="text-xs text-gray-500 pt-1 border-t border-petrol-100">
            Tipp: Mit „Nachweis Nutzung von Expertenstandards & Leitlinien" (Vorlage unten)
            dokumentieren Sie die Anwendung prüfungssicher.
          </li>
        </ul>
      )}
    </div>
  );
}
