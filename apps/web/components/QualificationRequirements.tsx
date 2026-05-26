"use client";

/**
 * QualificationRequirements — Orientierungs-Übersicht: welche Funktionsträger &
 * Qualifikationen ein ambulanter Dienst vorhalten muss und in welchem Rhythmus
 * Pflichtfortbildungen fällig werden. Prüfteil-abhängig (1a Pflege- / 1b
 * Betreuungsdienst).
 *
 * Bewusst als Orientierung gehalten — die exakten Anforderungen hängen von
 * Bundesland, Versorgungsvertrag und Leistungsart ab (Hinweis im UI).
 */

import { Card, CardHeader, CardTitle, CardBody, Badge, Alert } from "@/components/ui";

interface RoleReq {
  role: string;
  detail: string;
  norm: string;
  only?: "1a" | "1b";
}

interface TrainingReq {
  topic: string;
  rhythm: string;
  norm: string;
  only?: "1a" | "1b";
}

const ROLES: RoleReq[] = [
  {
    role: "Verantwortliche Pflegefachkraft (Leitung)",
    detail:
      "Examinierte Pflegefachkraft, mind. 2 Jahre hauptberufliche Tätigkeit (i. d. R. innerhalb der letzten 8 Jahre) + Weiterbildung für leitende Funktionen (mind. 460 Std.).",
    norm: "§ 71 SGB XI",
    only: "1a",
  },
  {
    role: "Verantwortliche Fachkraft (Leitung Betreuungsdienst)",
    detail:
      "Geeignete Fachkraft mit Leitungseignung und einschlägiger Berufserfahrung; Anforderungen analog § 71 SGB XI für Betreuungsdienste.",
    norm: "§ 71 SGB XI",
    only: "1b",
  },
  {
    role: "Stellvertretung der Leitung",
    detail: "Benannte Vertretung mit vergleichbarer Qualifikation für Abwesenheiten.",
    norm: "Versorgungsvertrag",
  },
  {
    role: "Qualitätsbeauftragte/r (QMB)",
    detail:
      "Verantwortlich für das interne Qualitätsmanagement; Qualifizierung als QM-Beauftragte/r empfohlen.",
    norm: "§ 113 SGB XI",
  },
  {
    role: "Hygienebeauftragte/r",
    detail:
      "Benannte Person mit Fortbildung Hygiene; verantwortlich für Hygieneplan und Schulungen.",
    norm: "§ 23 IfSG / RKI",
  },
  {
    role: "Datenschutzbeauftragte/r",
    detail:
      "Verpflichtend, wenn i. d. R. ≥ 20 Personen ständig mit automatisierter Verarbeitung beschäftigt sind oder Gesundheitsdaten umfangreich verarbeitet werden.",
    norm: "Art. 37 DSGVO / § 38 BDSG",
  },
  {
    role: "Betriebliche/r Ersthelfer/in",
    detail:
      "Ausgebildete Ersthelfer im Betrieb vorhalten (Anteil je nach Beschäftigtenzahl).",
    norm: "DGUV Vorschrift 1",
  },
  {
    role: "Betreuungskräfte",
    detail:
      "Qualifizierung nach Betreuungskräfte-Richtlinie (Orientierungspraktikum, Qualifizierungsmaßnahme, Praktikum).",
    norm: "§ 53c SGB XI",
    only: "1b",
  },
];

const TRAININGS: TrainingReq[] = [
  { topic: "Erste Hilfe (betriebliche Ersthelfer)", rhythm: "Auffrischung alle 2 Jahre", norm: "DGUV Vorschrift 1" },
  { topic: "Hygiene / Infektionsprävention", rhythm: "jährlich", norm: "§ 23 IfSG / RKI" },
  { topic: "Datenschutz & Schweigepflicht", rhythm: "jährlich (empfohlen)", norm: "Art. 32 DSGVO" },
  { topic: "Arbeitsschutz / Brandschutz-Unterweisung", rhythm: "jährlich", norm: "§ 12 ArbSchG / DGUV V1" },
  { topic: "Gewaltprävention & Deeskalation", rhythm: "jährlich (empfohlen)", norm: "QPR — Sicherheit & Schutz" },
  { topic: "Medizinprodukte / Behandlungspflege", rhythm: "Einweisung vor Erstnutzung, bei Bedarf", norm: "MPBetreibV", only: "1a" },
  { topic: "Notfall / Reanimation (Behandlungspflege)", rhythm: "jährlich (empfohlen)", norm: "Behandlungspflege", only: "1a" },
  { topic: "Pflegefachliche Fortbildung (Expertenstandards / DNQP)", rhythm: "laufend, jährlich nachweisen", norm: "§ 113a SGB XI", only: "1a" },
  { topic: "Pflichtfortbildung Betreuungskräfte", rhythm: "jährlich, mind. 16 Stunden", norm: "Betreuungskräfte-RL", only: "1b" },
];

export function QualificationRequirements({ pruefteil }: { pruefteil?: string | null }) {
  const pt = pruefteil === "1b" ? "1b" : "1a";
  const roles = ROLES.filter((r) => !r.only || r.only === pt);
  const trainings = TRAININGS.filter((t) => !t.only || t.only === pt);

  return (
    <div className="space-y-6">
      <Alert tone="info">
        <span className="font-semibold">Orientierung:</span> Diese Übersicht fasst
        die üblichen MD-relevanten Anforderungen für{" "}
        {pt === "1b" ? "Betreuungsdienste (Teil 1b)" : "Pflegedienste (Teil 1a)"}{" "}
        zusammen. Die verbindlichen Vorgaben hängen von Bundesland,
        Versorgungsvertrag und Leistungsart ab und ersetzen keine Rechtsberatung.
      </Alert>

      {/* Funktionsträger & Qualifikationen */}
      <Card>
        <CardHeader>
          <CardTitle>Erforderliche Funktionsträger & Qualifikationen</CardTitle>
          <p className="mt-1 text-sm text-gray-500">
            Diese Rollen sollten benannt und mit nachgewiesener Qualifikation
            hinterlegt sein.
          </p>
        </CardHeader>
        <CardBody className="px-6 py-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {roles.map((r) => (
              <div
                key={r.role}
                className="rounded-xl border border-gray-200 bg-white p-4 flex gap-3"
              >
                <div className="h-9 w-9 shrink-0 rounded-lg bg-petrol-50 text-petrol-700 grid place-items-center">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" />
                    <circle cx="12" cy="7" r="4" />
                  </svg>
                </div>
                <div className="min-w-0">
                  <div className="flex items-start gap-2 flex-wrap">
                    <span className="font-medium text-petrol-900 text-sm leading-tight">{r.role}</span>
                    <Badge tone="gray">{r.norm}</Badge>
                  </div>
                  <p className="text-sm text-gray-600 mt-1">{r.detail}</p>
                </div>
              </div>
            ))}
          </div>
        </CardBody>
      </Card>

      {/* Wiederkehrende Pflichtfortbildungen */}
      <Card>
        <CardHeader>
          <CardTitle>Wiederkehrende Pflichtfortbildungen & Fristen</CardTitle>
          <p className="mt-1 text-sm text-gray-500">
            Diese Themen sind regelmäßig zu schulen und in der Personalakte / im
            Fortbildungsnachweis zu dokumentieren.
          </p>
        </CardHeader>
        <CardBody className="px-6 py-5">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 text-left">
                  <th className="py-2 pr-4 font-medium text-gray-600">Thema</th>
                  <th className="py-2 pr-4 font-medium text-gray-600">Rhythmus / Frist</th>
                  <th className="py-2 font-medium text-gray-600">Grundlage</th>
                </tr>
              </thead>
              <tbody>
                {trainings.map((t) => (
                  <tr key={t.topic} className="border-b border-gray-50 last:border-0">
                    <td className="py-2 pr-4 text-gray-800">{t.topic}</td>
                    <td className="py-2 pr-4 text-gray-700 font-medium whitespace-nowrap">{t.rhythm}</td>
                    <td className="py-2 text-gray-500">{t.norm}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardBody>
      </Card>
    </div>
  );
}
