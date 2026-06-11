"use client";

/**
 * TabInferenz — visualisiert die WENN/DANN-Regel laut Mockup.
 *
 * Layout: 3-Spalten-Grid [WENN-Karte | → | DANN-Karte] auf >=sm,
 * stacked auf Mobile. Darunter die menschenlesbare Begruendung.
 *
 * Solange das Detail-Schema KEIN strukturiertes WENN/DANN-Tripel liefert
 * (Backend-Issue offen), zeigen wir die `inferenz_begruendung` als
 * DANN-Karten-Inhalt und den abgeleiteten Status (`erforderlich` /
 * `nicht-erforderlich`) als Output. Sobald das Backend Regel-Bedingungen
 * exposed, hier WENN-Karte mit Code-Bedingungen rendern.
 */

import type { PflichtStatusRead } from "@/hooks/useAtlasPflichten";
import { statusLabel } from "../StatusBadge";

interface TabInferenzProps {
  begruendung: string | null;
  /** Status, den die Regel ableitet — landet in der DANN-Karte als Output. */
  abgeleiteterStatus: PflichtStatusRead | null;
  /** Profil-Luecke verhindert eindeutige Bewertung — gelber Hinweis. */
  profilUnvollstaendig: boolean;
}

export function TabInferenz({
  begruendung,
  abgeleiteterStatus,
  profilUnvollstaendig,
}: TabInferenzProps) {
  if (!begruendung && !abgeleiteterStatus) {
    return (
      <section>
        <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
          <span aria-hidden className="text-petrol-500">
            ●
          </span>
          Warum gilt diese Pflicht für Sie?
        </h3>
        <p className="text-sm italic text-gray-500">
          Für diese Pflicht gibt es keine automatische Zuordnung — Sie
          entscheiden selbst, ob sie für Ihren Dienst gilt.
        </p>
      </section>
    );
  }

  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-petrol-500">
          ●
        </span>
        Warum gilt diese Pflicht für Sie?
      </h3>
      <div className="rounded-lg border border-dashed border-petrol-700 bg-petrol-50 p-5">
        <div className="mb-3 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
          Automatisch aus Ihrem Profil abgeleitet
        </div>

        <div className="mb-4 grid grid-cols-1 items-stretch gap-3 sm:grid-cols-[1fr_auto_1fr]">
          <div className="rounded-md border border-petrol-100 bg-white p-3">
            <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-gray-600">
              Wenn
            </div>
            <p className="text-sm font-medium leading-snug text-petrol-800">
              Ihr Profil (Größe, Leistungen, Prüfteil) passt zum
              Geltungsbereich dieser Pflicht
            </p>
          </div>
          <div
            aria-hidden
            className="self-center text-center text-2xl font-light text-petrol-500"
          >
            →
          </div>
          <div className="rounded-md border border-petrol-100 bg-white p-3">
            <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-gray-600">
              Dann
            </div>
            <p className="text-sm font-medium leading-snug text-petrol-800">
              {/* Lesbares Label statt Code-Slug („anlassbezogen-spaeter") —
                  die Zielgruppe liest hier eine Empfehlung, keinen Enum. */}
              Empfohlener Status:{" "}
              {abgeleiteterStatus ? statusLabel(abgeleiteterStatus) : "—"}
            </p>
          </div>
        </div>

        {begruendung && (
          <>
            <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
              Begründung
            </div>
            <p className="text-sm leading-relaxed text-gray-700">{begruendung}</p>
          </>
        )}

        {profilUnvollstaendig && (
          <p className="mt-3 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Für eine genauere Bewertung fehlt eine Profilangabe. Bitte im
            Profil ergänzen.
          </p>
        )}
      </div>
    </section>
  );
}
