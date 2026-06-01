"use client";

/**
 * TabWasZuTun — Beschreibung + Verantwortlich + Frequenz + erste Faelligkeit
 * laut Mockup. Zwei-Spalten-Grid fuer Verantwortlich/Frequenz unter dem
 * Beschreibungstext. Nachweis-Chips folgen darunter, falls vorhanden.
 */

interface NachweisShape {
  typ: string | null;
  format: string | null;
  aufbewahrung_jahre: number | null;
}

interface TabWasZuTunProps {
  beschreibung: string | null | undefined;
  verantwortlich: string[];
  frequenz: string;
  ersteFaelligkeit: string | null;
  nachweis: NachweisShape | null;
  /**
   * Cross-Link Atlas ↔ Readiness (Phase A): Readiness-Item-Codes (z.B.
   * "5.2.1"), zu denen diese Atlas-Pflicht gehoert. Leere Liste = kein
   * Mapping → keine Pill-Reihe.
   */
  readinessQbRefs?: string[];
}

import { Badge } from "@/components/ui";

export function TabWasZuTun({
  beschreibung,
  verantwortlich,
  frequenz,
  ersteFaelligkeit,
  nachweis,
  readinessQbRefs,
}: TabWasZuTunProps) {
  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-petrol-500">
          ●
        </span>
        Was ist zu tun
      </h3>

      {beschreibung && (
        <p className="mb-4 whitespace-pre-line text-[0.9375rem] leading-relaxed text-gray-700">
          {beschreibung}
        </p>
      )}

      <div className="mb-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-md bg-gray-100 p-4">
          <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-gray-600">
            Verantwortlich
          </div>
          {verantwortlich.length === 0 ? (
            <p className="text-sm text-gray-500">—</p>
          ) : (
            <ul className="ml-4 list-disc text-sm leading-relaxed text-gray-900">
              {verantwortlich.map((v) => (
                <li key={v}>{v}</li>
              ))}
            </ul>
          )}
        </div>
        <div className="rounded-md bg-gray-100 p-4">
          <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-gray-600">
            Frequenz
          </div>
          <div className="text-sm leading-relaxed text-gray-900">
            <div>
              <strong>Rhythmus:</strong> {frequenz || "—"}
            </div>
            {ersteFaelligkeit && (
              <div>
                <strong>Erste Faelligkeit:</strong>{" "}
                <span className="font-semibold text-green-700">
                  {ersteFaelligkeit}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {readinessQbRefs && readinessQbRefs.length > 0 && (
        <div className="mb-4 rounded-md border border-petrol-100 bg-petrol-50 p-3">
          <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
            Cross-Ref: Readiness-Check
          </div>
          <p className="mb-2 text-xs text-petrol-800">
            Dieser Atlas-Eintrag gehoert zu folgenden Readiness-Items:
          </p>
          <div className="flex flex-wrap items-center gap-1.5">
            {readinessQbRefs.map((qb) => (
              <a
                key={qb}
                href={`/readiness/aspect/${encodeURIComponent(qb)}`}
                className="inline-flex items-center gap-1 rounded-full border border-petrol-300 bg-white px-2.5 py-0.5 text-xs font-semibold text-petrol-700 hover:bg-petrol-100"
                title={`Im Readiness-Wizard QB ${qb} oeffnen`}
              >
                <span aria-hidden>→</span>
                Im Readiness: QB {qb}
              </a>
            ))}
          </div>
        </div>
      )}

      {nachweis &&
        (nachweis.typ ||
          nachweis.format ||
          nachweis.aufbewahrung_jahre != null) && (
          <div className="mt-2">
            <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-gray-600">
              Nachweis
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              {nachweis.typ && <Badge tone="gray">Typ: {nachweis.typ}</Badge>}
              {nachweis.format && (
                <Badge tone="gray">Format: {nachweis.format}</Badge>
              )}
              {nachweis.aufbewahrung_jahre != null && (
                <Badge tone="gray">
                  Aufbewahrung: {nachweis.aufbewahrung_jahre} J.
                </Badge>
              )}
            </div>
          </div>
        )}
    </section>
  );
}
