"use client";

/**
 * HeuteActions — Liste der heute zu erledigenden To-Dos (max 5 sichtbar).
 *
 * Quellen:
 *   - Delegationen (/api/delegations?status=offen) — werden vom Parent
 *     bereits geladen und als Prop reingereicht.
 *   - Klaerungs-Pflichten (status='klaerung-noetig' aus useAtlasPflichten).
 *   - Snapshot-Reminder (statisch, wenn lange kein Snapshot — Sprint X).
 *
 * Wir aggregieren die Items hier zentral, damit das Dashboard kein eigenes
 * Filter-/Sort-Wissen pflegen muss.
 */

import Link from "next/link";

export interface HeuteItem {
  id: string;
  icon: string;
  title: string;
  subtitle: string;
  cta: string;
  href: string;
  tone: "amber" | "blue" | "petrol";
}

interface Props {
  items: HeuteItem[];
}

const TONE_BORDER: Record<HeuteItem["tone"], string> = {
  amber: "border-l-amber-500",
  blue: "border-l-cta",
  petrol: "border-l-petrol-700",
};

export function HeuteActions({ items }: Props) {
  const visible = items.slice(0, 5);
  const count = items.length;

  return (
    <section className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <div className="flex items-baseline justify-between mb-3.5">
        <h2 className="text-xl font-bold text-petrol-900 m-0">Heute</h2>
        <span className="text-xs text-gray-400">
          {count === 0
            ? "Alles im grünen Bereich"
            : `${count} ${count === 1 ? "Punkt" : "Punkte"} zu erledigen`}
        </span>
      </div>
      {visible.length === 0 ? (
        <div className="flex items-center gap-3 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-800">
          <span className="text-xl">✓</span>
          Heute steht nichts Akutes an — gute Gelegenheit für einen Snapshot.
        </div>
      ) : (
        <ul className="m-0 p-0 list-none flex flex-col gap-2.5">
          {/* Mobil bricht der CTA in eine eigene Zeile, statt die schmale
              Textspalte zu übermalen (R16-Design D7-1). */}
          {visible.map((item) => (
            <li
              key={item.id}
              className={`flex flex-wrap sm:flex-nowrap items-center gap-3.5 p-3.5 rounded-lg border border-gray-200 border-l-4 ${TONE_BORDER[item.tone]} bg-gray-50 transition-colors hover:border-petrol-300 hover:bg-petrol-50`}
            >
              <span className="text-2xl flex-none" aria-hidden="true">
                {item.icon}
              </span>
              <div className="flex-1 min-w-0">
                <div className="text-sm font-semibold text-petrol-900 break-words">{item.title}</div>
                <div className="text-xs text-gray-600 leading-relaxed break-words">{item.subtitle}</div>
              </div>
              <Link
                href={item.href}
                className="basis-full sm:basis-auto sm:flex-none text-right text-sm font-semibold text-cta whitespace-nowrap hover:underline"
              >
                {item.cta} →
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
