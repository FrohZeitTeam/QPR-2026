"use client";

/**
 * TarifÜbersicht — Konto „Tarif & Funktionen".
 *
 * QPR-2026 hat EIN Geschäftsmodell: kostenlose Diagnose + ein bezahlter
 * Vollzugang (80 € netto/Monat pro Dienst, 24 Monate Laufzeit). Es gibt KEINE
 * Tarif-Staffelung. Diese Komponente zeigt daher den tatsächlichen Status
 * (Free / Trial / Vollzugang) und den einen Vollzugang-Tarif mit Leistungsumfang.
 * Buchung/Upgrade läuft persönlich (kein Self-Service-Checkout).
 */

import type { Org } from "@/lib/types";
import { resolveTier, isPaidTier } from "@/lib/capabilities";
import { ButtonLink } from "./Button";

const SUPPORT_EMAIL = "info@froehlichdienste.de";

// Leistungsumfang des Vollzugangs (entspricht dem, was die Landingpage zusagt).
const VOLLZUGANG_FEATURES: string[] = [
  "Readiness-Check / Diagnose über alle Qualitätsbereiche",
  "Eigene Dokumente einbinden + Prüfungsmappe (ZIP & Gesamt-PDF)",
  "Ereignis- & Risikolog",
  "Dokumente generieren (35+ geprüfte Vorlagen)",
  "Word-Export (.docx)",
  "Weitere Formate (Aushang, Karte, ausfüllbares Formular)",
  "Versionierung & Dokumentenlenkung",
  "Mitarbeiter- & Qualifikationsverwaltung",
  "Mehrere Nutzer · Support inklusive",
];

// Was auch nach einer Kündigung bestehen bleibt (ersetzt die frühere „Free"-Spalte:
// es gibt keinen dauerhaft kostenlosen Tarif mehr — der Platz erklärt stattdessen
// die revisionssichere Aufbewahrung).
const RETENTION_POINTS: string[] = [
  "Alle erstellten & hochgeladenen Dokumente bleiben gespeichert",
  "Revisionssicher archiviert · DSGVO-konform, Server in Deutschland",
  "Jederzeit als ZIP & PDF exportierbar — kein Datenverlust",
];

function CheckRow({ text, on = true }: { text: string; on?: boolean }) {
  return (
    <li className="flex items-start gap-2 text-sm">
      {on ? (
        <svg className="w-4 h-4 mt-0.5 shrink-0 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
      ) : (
        <span className="text-gray-300 shrink-0">—</span>
      )}
      <span className="text-gray-700">{text}</span>
    </li>
  );
}

interface TarifMatrixProps {
  org: Org | null;
}

export function TarifMatrix({ org }: TarifMatrixProps) {
  const tier = resolveTier(org);
  const isTrial = tier === "trial" || org?.trial_active === true;
  const isPaid = isPaidTier(org) && !isTrial;
  const trialDays = org?.trial_days_left ?? null;

  // Status-Zeile
  let statusLabel = "Kostenlose Diagnose (Free)";
  let statusTone = "bg-gray-100 text-gray-700 border-gray-300";
  if (isPaid) {
    statusLabel = "Vollzugang aktiv";
    statusTone = "bg-green-50 text-green-700 border-green-300";
  } else if (isTrial) {
    statusLabel =
      trialDays != null
        ? `Testphase aktiv — noch ${trialDays} Tag${trialDays === 1 ? "" : "e"}`
        : "Testphase aktiv";
    statusTone = "bg-[#eaf4fb] text-[#1A5276] border-[#2E86C1]/40";
  }

  const subject = encodeURIComponent(
    `Vollzugang QM-Cockpit (${org?.name ?? "Organisation"})`
  );
  const body = encodeURIComponent(
    `Hallo,\n\nwir möchten den QM-Cockpit-Vollzugang buchen.\n\nOrganisation: ${
      org?.name ?? ""
    }\n\nViele Grüße`
  );
  const mailtoHref = `mailto:${SUPPORT_EMAIL}?subject=${subject}&body=${body}`;

  return (
    <div className="space-y-5">
      {/* Status */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-gray-500">Aktueller Status:</span>
        <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold border ${statusTone}`}>
          {statusLabel}
        </span>
      </div>

      {isTrial && (
        <p className="text-sm text-gray-600">
          In der Testphase stehen Ihnen alle Funktionen des Vollzugangs zur
          Verfügung. Und keine Sorge: Ihre Dokumente bleiben dauerhaft
          revisionssicher bei uns verwahrt — auch wenn Sie später kündigen.
        </p>
      )}

      {/* Zwei Karten: Aufbewahrungs-Zusicherung vs. Vollzugang */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Aufbewahrung — auch nach Kündigung */}
        <div className="rounded-xl border border-gray-200 bg-petrol-50/40 p-5">
          <h3 className="font-semibold text-gray-800">Auch nach einer Kündigung</h3>
          <p className="mt-1 flex items-center gap-2 text-lg font-bold text-petrol-800">
            <svg className="w-6 h-6 shrink-0 text-petrol-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8} aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 3l7 3v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4" />
            </svg>
            Revisionssicher verwahrt
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Ihre Dokumente bleiben bei uns gespeichert — Sie verlieren nichts.
          </p>
          <ul className="mt-4 space-y-2">
            {RETENTION_POINTS.map((f) => (
              <CheckRow key={f} text={f} />
            ))}
          </ul>
        </div>

        {/* Vollzugang */}
        <div className="rounded-xl border-2 border-cta p-5 relative">
          <span className="absolute -top-3 left-5 bg-cta text-white text-[10px] font-semibold uppercase tracking-wide px-2.5 py-0.5 rounded-full">
            Voller Funktionsumfang
          </span>
          <h3 className="font-semibold text-gray-800">QM-Cockpit Vollzugang</h3>
          <p className="mt-1 text-2xl font-bold text-petrol-800">
            80 €{" "}
            <span className="text-sm font-normal text-gray-500">
              netto / Monat · pro Dienst
            </span>
          </p>
          <p className="text-xs text-gray-500 mt-0.5">
            24 Monate Laufzeit · 14 Tage kostenlos testen
          </p>
          <ul className="mt-4 space-y-2">
            {VOLLZUGANG_FEATURES.map((f) => (
              <CheckRow key={f} text={f} />
            ))}
          </ul>
        </div>
      </div>

      {/* Buchung / Kontakt */}
      {!isPaid && (
        <div className="flex flex-col sm:flex-row sm:items-center gap-3 pt-1">
          <ButtonLink
            href={mailtoHref}
            external
            variant="primary"
            size="md"
            leftIcon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 8l7.89 4.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
            }
          >
            Vollzugang buchen
          </ButtonLink>
          <span className="text-xs text-gray-400">
            Einrichtung & Buchung begleiten wir persönlich — Sie schreiben uns,
            wir melden uns. Keine Zahlung im Tool.
          </span>
        </div>
      )}
    </div>
  );
}
