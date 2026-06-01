"use client";

/**
 * MappeStatus — linke Spalte des 3-Spalten-Blocks:
 * Fortschrittsring + Mappen-Meta + PDF-Thumbnail.
 */

import Link from "next/link";

interface Props {
  /** Anteil erfuellter Pflichten (0-100). */
  pct: number;
  /** Anzahl erfuellte Pflichten. */
  erfuellt: number;
  /** Anzahl bewertbare/relevante Pflichten. */
  total: number;
  /** Anzahl gespeicherte Snapshots (Sprint X — kommt aus /api/mappe/snapshots). */
  snapshots?: number;
}

const RING_R = 36;
const RING_CIRC = 2 * Math.PI * RING_R; // ~226.19

export function MappeStatus({ pct, erfuellt, total, snapshots = 0 }: Props) {
  const offset = RING_CIRC * (1 - pct / 100);

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 flex flex-col">
      <div className="flex items-center justify-between mb-3.5">
        <h3 className="text-base font-bold text-petrol-900 m-0">Pruefungsmappe</h3>
        <Link href="/cockpit/mappe" className="text-sm text-cta hover:underline">
          Bearbeiten →
        </Link>
      </div>

      <div className="flex items-center gap-4 p-3.5 bg-petrol-50 rounded-lg mb-4">
        <svg viewBox="0 0 80 80" width="80" height="80" className="flex-none" role="img" aria-label={`Fortschritt ${pct} Prozent`}>
          <circle cx="40" cy="40" r={RING_R} fill="none" stroke="#E5E7EB" strokeWidth="6" />
          <circle
            cx="40"
            cy="40"
            r={RING_R}
            fill="none"
            stroke="#2471A3"
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={RING_CIRC}
            strokeDashoffset={offset}
            transform="rotate(-90 40 40)"
          />
          <text x="40" y="44" textAnchor="middle" className="fill-petrol-900" style={{ fontSize: 16, fontWeight: 700 }}>
            {pct}%
          </text>
        </svg>
        <div className="min-w-0">
          <div className="text-sm font-bold text-petrol-900">Pruefungsmappe</div>
          <div className="text-xs text-gray-600">
            {erfuellt} von {total} Pflichten erfuellt
          </div>
          <div className="text-xs text-gray-600">
            {snapshots} Snapshot{snapshots === 1 ? "" : "s"} gespeichert
          </div>
        </div>
      </div>

      {/* PDF-Thumbnail */}
      <div className="relative flex-1 min-h-[160px] flex items-center justify-center">
        <div className="absolute top-2 z-0 w-[130px] bg-gray-100 border border-gray-300 rounded shadow-md -rotate-3" style={{ aspectRatio: "1 / 1.414" }} aria-hidden="true" />
        <div className="relative z-10 w-[130px] bg-white border border-gray-300 rounded shadow-md p-3.5 flex flex-col gap-2" style={{ aspectRatio: "1 / 1.414" }} aria-hidden="true">
          <div className="h-2 bg-petrol-500 rounded w-[80%] mb-1" />
          <div className="h-[5px] bg-gray-200 rounded" />
          <div className="h-[5px] bg-gray-200 rounded w-3/5" />
          <div className="h-[5px] bg-gray-200 rounded" />
          <div className="h-[5px] bg-gray-200 rounded w-3/5" />
          <div className="h-[5px] bg-gray-200 rounded" />
          <div className="h-[5px] bg-gray-200 rounded w-3/5" />
          <span className="absolute bottom-2 right-2 text-[9px] font-bold text-gray-400 tracking-wider">
            PDF
          </span>
        </div>
      </div>
    </div>
  );
}
