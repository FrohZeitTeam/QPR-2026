"use client";

/**
 * „Laufend aktuell halten" — Übersicht der Dokumente/Nachweise, die im
 * Tagesgeschäft täglich bzw. wöchentlich gepflegt werden müssen, damit der
 * Dienst prüfungsfähig bleibt. Prüfteil-abhängig (1a/1b).
 */

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import type { Org } from "@/lib/types";
import { PageHeader, Card, CardHeader, CardTitle, CardBody, Badge, Alert } from "@/components/ui";
import { HeuteWaechter } from "@/components/cockpit/HeuteWaechter";

interface Item {
  name: string;
  hint: string;
  only?: "1a" | "1b";
}

const DAILY: Item[] = [
  { name: "Pflege- / Betreuungsdokumentation (Verlaufsbericht)", hint: "Je Klient:in zeitnah nach dem Einsatz fortschreiben." },
  { name: "Leistungsnachweise", hint: "Erbrachte Leistungen je Einsatz dokumentieren und unterschreiben lassen." },
  { name: "Medikamentengabe / Verabreichungsnachweis", hint: "Jede Gabe abzeichnen (sofern angeordnet).", only: "1a" },
  { name: "Vitalwerte / Blutzucker / Bilanzierung", hint: "Bei ärztlicher Anordnung pro Messung eintragen.", only: "1a" },
  { name: "Wunddokumentation", hint: "Bei jedem Verbandwechsel fortschreiben.", only: "1a" },
  { name: "Schmerzerfassung", hint: "Bei Schmerzpatient:innen je Einsatz erfassen.", only: "1a" },
  { name: "Tagesstruktur- / Betreuungsnachweis", hint: "Durchgeführte Betreuungsangebote je Einsatz festhalten.", only: "1b" },
  { name: "Ereignis-/Risikolog", hint: "Stürze, Beschwerden, Gewalt, besondere Vorkommnisse — unverzüglich eintragen." },
];

const WEEKLY: Item[] = [
  { name: "Dienst- & Tourenplanung", hint: "Aktuell halten, Vertretungen und Qualifikationen berücksichtigen." },
  { name: "Pflege- / Betreuungsplanung (Maßnahmenplan)", hint: "Bei Veränderung sofort, sonst im festgelegten Turnus evaluieren." },
  { name: "Risikoassessments (Sturz, Dekubitus, Ernährung)", hint: "Bei Veränderung neu bewerten, sonst turnusmäßig.", only: "1a" },
  { name: "Risikoeinschätzung (Selbst-/Fremdgefährdung, Destabilisierung)", hint: "Bei Veränderung neu bewerten, sonst turnusmäßig.", only: "1b" },
  { name: "Übergabe- / Teambesprechungsprotokolle", hint: "Regelmäßige Übergaben dokumentieren." },
];

function ItemList({ items, pt }: { items: Item[]; pt: "1a" | "1b" }) {
  const filtered = items.filter((i) => !i.only || i.only === pt);
  return (
    <ul className="divide-y divide-gray-100">
      {filtered.map((i) => (
        <li key={i.name} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
          <span className="mt-0.5 grid h-6 w-6 flex-none place-items-center rounded-full bg-petrol-50 text-petrol-600" aria-hidden="true">
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          </span>
          <div className="min-w-0">
            <p className="text-sm font-medium text-gray-800">{i.name}</p>
            <p className="mt-0.5 text-sm text-gray-500">{i.hint}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}

export default function LaufendPage() {
  const [org, setOrg] = useState<Org | null>(null);

  useEffect(() => {
    apiFetch<Org>("/api/org").then(setOrg).catch(() => null);
  }, []);

  const pt: "1a" | "1b" = org?.pruefteil === "1b" ? "1b" : "1a";

  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Laufend aktuell halten"
        description="Diese Dokumente und Nachweise leben vom Tagesgeschäft. Werden sie nicht laufend gepflegt, fällt das in der MD-Prüfung sofort auf — unabhängig davon, wie gut die Konzepte sind."
      />

      <div className="space-y-6">
        {/* Live-Fristen-Wächter: was heute konkret ansteht (#14) */}
        <HeuteWaechter />

        <Alert tone="warning">
          Die MD-Prüfung bewertet <span className="font-semibold">Ergebnisqualität</span> anhand
          der realen Versorgung. Aktuelle, lückenlose laufende Nachweise sind dabei
          entscheidend — eine gute Vorlage allein genügt nicht.
        </Alert>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <CardTitle>Täglich pflegen</CardTitle>
                <Badge tone="petrol">je Einsatz</Badge>
              </div>
            </CardHeader>
            <CardBody className="px-6 py-5">
              <ItemList items={DAILY} pt={pt} />
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <CardTitle>Wöchentlich / regelmäßig prüfen</CardTitle>
                <Badge tone="gray">Turnus</Badge>
              </div>
            </CardHeader>
            <CardBody className="px-6 py-5">
              <ItemList items={WEEKLY} pt={pt} />
            </CardBody>
          </Card>
        </div>

        <div className="flex flex-wrap gap-3">
          <Link
            href="/ereignisse"
            className="inline-flex items-center gap-2 px-4 py-2 bg-cta text-white text-sm font-medium rounded-md hover:bg-cta-hover transition-colors"
          >
            Zum Ereignislog
          </Link>
          <Link
            href="/dokumente"
            className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50 transition-colors"
          >
            Zu Dokumente & Mappe
          </Link>
        </div>

        <p className="text-xs text-gray-400">
          Orientierung nach den üblichen MD-Anforderungen für{" "}
          {pt === "1b" ? "Betreuungsdienste (Teil 1b)" : "Pflegedienste (Teil 1a)"};
          die konkreten Pflichten richten sich nach Versorgungsvertrag und Leistungsart.
        </p>
      </div>
    </div>
  );
}
