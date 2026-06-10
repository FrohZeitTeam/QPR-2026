"use client";

/**
 * QuelleBox — Petrol-light Card mit Primaerquelle laut Mockup.
 *
 * Enthaelt: Gesetz, Paragraph (mono), externer Link mit ↗, Abgerufen-Datum
 * und lokale-Kopie-Indikator. Wird IMMER prominent oben gerendert, ueber
 * den Tabs — die Quelle ist das Vertrauensanker des Atlas-Eintrags.
 */

interface QuelleBoxProps {
  gesetz: string;
  paragraph: string | null;
  link: string;
  abgerufen: string; // ISO date
  lokalKopie: string | null;
  fundstelle?: string | null;
  /** Zitierfähige Fassungs-Angabe (Radar Stufe 1). */
  fassung?: string | null;
  /** Letzte Verifikation gegen die Primärquelle (ISO-Datum). */
  verifiziertAm?: string | null;
}

function fmtDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function QuelleBox({
  gesetz,
  paragraph,
  link,
  abgerufen,
  lokalKopie,
  fundstelle,
  fassung,
  verifiziertAm,
}: QuelleBoxProps) {
  return (
    <div className="mb-6 rounded-md border border-petrol-100 border-l-4 border-l-petrol-700 bg-petrol-50 px-5 py-4">
      <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
        Primaerquelle
      </div>
      <div className="text-base font-semibold text-petrol-800">{gesetz}</div>
      {paragraph && (
        <div className="mt-1 font-mono text-[0.8125rem] text-petrol-700">
          {paragraph}
        </div>
      )}
      <a
        href={link}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-cta hover:underline"
      >
        {link}
        <span aria-hidden>↗</span>
      </a>
      {fundstelle && (
        <div className="mt-1 text-xs text-gray-600">Fundstelle: {fundstelle}</div>
      )}
      {fassung && (
        <div className="mt-2 text-xs leading-relaxed text-gray-600">
          <span className="font-medium text-gray-700">Fassung:</span> {fassung}
        </div>
      )}
      <div className="mt-2 text-xs italic text-gray-600">
        Abgerufen {fmtDate(abgerufen)}
        {verifiziertAm ? ` · zuletzt gegen die Primärquelle verifiziert am ${fmtDate(verifiziertAm)}` : ""}
        {lokalKopie ? " · lokale Kopie ✓" : ""}
      </div>
    </div>
  );
}
