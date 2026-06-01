"use client";

/**
 * QuellenPills — Pille-Wolke fuer "Erwartete Quellen" (weisser Hintergrund,
 * Petrol-Border) bzw. "Atlas-Pflicht-IDs" (Petrol-Fill, weisser Text, klickbar).
 *
 * Backend liefert ``erwartete_quellen`` aktuell als Freitext-String. Wir splitten
 * an Newlines + Kommas, leere Eintraege werden gefiltert. Atlas-Pflicht-IDs
 * kommen schon als string[].
 */

import Link from "next/link";

interface SourcePillsProps {
  /** Roh-Text, z. B. "DNQP 2020, AWMF S3\nQPR-Richtlinie 2026". */
  text: string | null | undefined;
}

export function QuellenPills({ text }: SourcePillsProps) {
  const items = parseSources(text);
  if (items.length === 0) {
    return <p className="text-xs italic text-gray-400">Keine Quellen hinterlegt.</p>;
  }
  return (
    <div className="flex flex-wrap gap-1.5">
      {items.map((q, i) => (
        <span
          key={`${q}-${i}`}
          className="inline-flex items-center rounded-full border border-petrol-600 bg-white px-2.5 py-0.5 text-xs font-medium text-petrol-700"
        >
          {q}
        </span>
      ))}
    </div>
  );
}

interface AtlasPillsProps {
  ids: string[];
  /** Pfad-Praefix (default /cockpit/atlas) — fuer Tests / Story-Variants. */
  hrefBase?: string;
}

export function AtlasPflichtPills({ ids, hrefBase = "/cockpit/atlas" }: AtlasPillsProps) {
  if (ids.length === 0) {
    return (
      <p className="text-xs italic text-gray-400">
        Noch keine Atlas-Pflicht-IDs verknuepft.
      </p>
    );
  }
  return (
    <div className="flex flex-wrap gap-1.5">
      {ids.map((pid) => (
        <Link
          key={pid}
          href={`${hrefBase}?pflicht=${encodeURIComponent(pid)}`}
          className="inline-flex items-center gap-1 rounded-full border border-petrol-600 bg-petrol-600 px-2.5 py-0.5 text-xs font-medium text-white transition-colors hover:bg-petrol-800 hover:text-white"
        >
          <span className="font-mono">{pid}</span>
          <span aria-hidden="true">↗</span>
        </Link>
      ))}
    </div>
  );
}

function parseSources(text: string | null | undefined): string[] {
  if (!text) return [];
  return text
    .split(/[\n,;]+/)
    .map((s) => s.replace(/^[-*+]\s*/, "").trim())
    .filter((s) => s.length > 0);
}
