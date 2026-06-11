"use client";

/**
 * TabInferenz — „Warum gilt das für Sie?" als WENN/DANN-Karte.
 *
 * Die WENN-Karte zeigt die KONKRETEN Geltungsbereichs-Kriterien der Pflicht
 * aus dem Atlas (Einrichtungstyp, Leistungen, Betriebsgröße, Bundesland) —
 * nicht den früheren Platzhalter-Satz. Fallback-Kette: Kriterien →
 * Begründungstext → generischer Satz.
 */

import type { PflichtStatusRead } from "@/hooks/useAtlasPflichten";
import { statusLabel } from "../StatusBadge";

interface GeltungsbereichLike {
  rechtsform?: string[];
  groesse?: Record<string, number>;
  branche?: string[];
  bundesland?: string | string[];
  leistung?: string[];
}

interface TabInferenzProps {
  begruendung: string | null;
  /** Status, den die Regel ableitet — landet in der DANN-Karte als Output. */
  abgeleiteterStatus: PflichtStatusRead | null;
  /** Profil-Luecke verhindert eindeutige Bewertung — gelber Hinweis. */
  profilUnvollstaendig: boolean;
  /** Geltungsbereich der Pflicht (Atlas) — Quelle der konkreten WENN-Kriterien. */
  geltungsbereich?: GeltungsbereichLike | null;
}

const BRANCHE_LABELS: Record<string, string> = {
  "pflege-ambulant": "Ambulanter Pflegedienst",
  "betreuung-ambulant": "Ambulanter Betreuungsdienst",
  "intensivpflege-ambulant": "Ambulante Intensivpflege",
  tagespflege: "Tagespflege",
  "pflege-stationaer": "Stationäre Pflege",
  kurzzeitpflege: "Kurzzeitpflege",
  hospiz: "Hospiz",
};

const LEISTUNG_LABELS: Record<string, string> = {
  "sgb-xi": "Pflegeleistungen (SGB XI)",
  "sgb-v-haeusliche-krankenpflege": "Häusliche Krankenpflege (SGB V)",
  "sgb-v-haushaltshilfe": "Haushaltshilfe (SGB V)",
  "private-zahler": "Privatzahler-Leistungen",
  "verhinderungspflege-§39": "Verhinderungspflege (§ 39 SGB XI)",
  "entlastungsleistungen-§45b": "Entlastungsleistungen (§ 45b SGB XI)",
  "tagespflege-§41": "Tagespflege (§ 41 SGB XI)",
  "kurzzeitpflege-§42": "Kurzzeitpflege (§ 42 SGB XI)",
};

/** Slug-Fallback: "sgb-v-irgendwas" → "SGB V Irgendwas". */
function prettySlug(slug: string): string {
  return slug
    .split("-")
    .map((w) =>
      ["sgb", "v", "xi", "ifsg", "dguv"].includes(w.toLowerCase())
        ? w.toUpperCase()
        : w.charAt(0).toUpperCase() + w.slice(1),
    )
    .join(" ");
}

const label = (map: Record<string, string>) => (slug: string) =>
  map[slug] ?? prettySlug(slug);

/**
 * Baut die konkreten WENN-Kriterien aus dem Geltungsbereich.
 * Leeres Array = Pflicht gilt ohne Einschränkung (oder Daten fehlen).
 */
function wennKriterien(g: GeltungsbereichLike | null | undefined): string[] {
  if (!g) return [];
  const out: string[] = [];

  if (g.branche?.length) {
    out.push(g.branche.map(label(BRANCHE_LABELS)).join(" oder "));
  }
  if (g.leistung?.length) {
    out.push(`Leistungen: ${g.leistung.map(label(LEISTUNG_LABELS)).join(", ")}`);
  }
  const min = g.groesse?.min_beschaeftigte;
  const max = g.groesse?.max_beschaeftigte;
  if (min && min > 1 && max) out.push(`${min} bis ${max} Beschäftigte`);
  else if (min && min > 1) out.push(`ab ${min} Beschäftigten`);
  else if (max) out.push(`bis ${max} Beschäftigte`);
  if (g.groesse?.min_patienten) {
    out.push(`ab ${g.groesse.min_patienten} versorgten Personen`);
  }
  if (g.bundesland && g.bundesland !== "alle") {
    const laender = Array.isArray(g.bundesland) ? g.bundesland : [g.bundesland];
    out.push(`Bundesland: ${laender.join(", ")}`);
  }
  if (g.rechtsform?.length && !g.rechtsform.includes("alle")) {
    out.push(`Rechtsform: ${g.rechtsform.map(prettySlug).join(", ")}`);
  }
  return out;
}

export function TabInferenz({
  begruendung,
  abgeleiteterStatus,
  profilUnvollstaendig,
  geltungsbereich,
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

  const kriterien = wennKriterien(geltungsbereich);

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
            {kriterien.length > 0 ? (
              <ul className="m-0 list-none space-y-1 p-0 text-sm font-medium leading-snug text-petrol-800">
                {kriterien.map((k) => (
                  <li key={k} className="flex gap-1.5">
                    <span aria-hidden className="text-petrol-400">
                      •
                    </span>
                    {k}
                  </li>
                ))}
              </ul>
            ) : begruendung ? (
              <p className="text-sm font-medium leading-snug text-petrol-800">
                {begruendung}
              </p>
            ) : (
              <p className="text-sm font-medium leading-snug text-petrol-800">
                Ihr Profil passt zum Geltungsbereich dieser Pflicht
              </p>
            )}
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
              Empfohlener Status:{" "}
              {abgeleiteterStatus ? statusLabel(abgeleiteterStatus) : "—"}
            </p>
          </div>
        </div>

        {/* Begründung nur zusätzlich zeigen, wenn sie nicht schon die
            WENN-Karte füllt — sonst stünde derselbe Text doppelt da. */}
        {begruendung && kriterien.length > 0 && (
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
