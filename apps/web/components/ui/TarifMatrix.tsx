"use client";

/**
 * TarifMatrix — Tarif- & Funktionsübersicht für die Konto-Seite (Phase 5).
 *
 * Zeigt eine Tabelle der vier kaufbaren Tarife (Free/Basis/Pro/Integration)
 * × Kernfunktionen mit Häkchen. Der aktuelle Tarif wird hervorgehoben.
 * Ein „Upgrade"-CTA verlinkt per mailto an den Support (keine Zahlungsintegration).
 */

import type { Org } from "@/lib/types";
import {
  PURCHASABLE_TIERS,
  TIER_CAPABILITIES,
  TIER_LABEL,
  resolveTier,
  tierLabel,
  type Capability,
  type Tier,
} from "@/lib/capabilities";

// Support-Adresse für den Upgrade-CTA (Platzhalter — keine Zahlungsintegration).
const SUPPORT_EMAIL = "support@froehlichdienste.de";

// Preispunkte je Tarif (Anzeige).
const TIER_PRICE: Record<Exclude<Tier, "trial">, string> = {
  free: "0 €",
  basis: "39 €/Mon",
  pro: "89 €/Mon",
  integration: "ab 149 €/Mon",
};

// Kernfunktionen für die Vergleichszeilen.
const FEATURE_ROWS: { cap: Capability; label: string }[] = [
  { cap: "diagnose", label: "Readiness-Check / Diagnose" },
  { cap: "mappe", label: "Dokumente & Prüfungsmappe" },
  { cap: "events", label: "Ereignislog" },
  { cap: "generator", label: "Dokumente generieren (Entwürfe)" },
  { cap: "word_export", label: "Word-Export (.docx)" },
  { cap: "dual_use", label: "Weitere Formate (Aushang, Karte, Formular)" },
  { cap: "versioning", label: "Versionierung & Lebenszyklus" },
  { cap: "integration", label: "Stammdaten-Import (Pflegesoftware)" },
  { cap: "multi_site", label: "Mehrere Standorte" },
];

function Check() {
  return (
    <svg
      className="w-4 h-4 text-green-600 mx-auto"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2.5}
      aria-label="enthalten"
      role="img"
    >
      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
    </svg>
  );
}

function Dash() {
  return (
    <span className="text-gray-300 mx-auto block text-center" aria-label="nicht enthalten">
      —
    </span>
  );
}

interface TarifMatrixProps {
  org: Org | null;
}

export function TarifMatrix({ org }: TarifMatrixProps) {
  const currentTier = resolveTier(org);
  const isTrial = currentTier === "trial" || org?.trial_active === true;

  // Im Trial gilt für die Hervorhebung „Pro" als Vorschau-Tarif.
  const highlightTier: Exclude<Tier, "trial"> =
    currentTier === "trial" ? "pro" : currentTier;

  const upgradeSubject = encodeURIComponent(
    `Upgrade-Anfrage QPR-2026 (${org?.name ?? "Organisation"})`
  );
  const upgradeBody = encodeURIComponent(
    `Hallo,\n\nwir möchten unseren QPR-2026-Tarif upgraden.\n\nAktueller Tarif: ${tierLabel(
      org
    )}\nOrganisation: ${org?.name ?? ""}\n\nViele Grüße`
  );
  const mailtoHref = `mailto:${SUPPORT_EMAIL}?subject=${upgradeSubject}&body=${upgradeBody}`;

  return (
    <div className="space-y-5">
      <p className="text-sm text-gray-500">
        Ihr aktueller Tarif ist{" "}
        <span className="font-semibold text-gray-800">{tierLabel(org)}</span>.
        {isTrial && (
          <span className="ml-1">
            Im Trial stehen Ihnen die Pro-Funktionen zum Testen zur Verfügung.
          </span>
        )}{" "}
        Preise verstehen sich flat pro Dienst; ein Jahresabo ist günstiger.
      </p>

      <div className="overflow-x-auto">
        <table className="w-full text-sm border-separate border-spacing-0">
          <thead>
            <tr>
              <th className="text-left py-2 pr-4 font-medium text-gray-600 align-bottom">
                Funktion
              </th>
              {PURCHASABLE_TIERS.map((t) => {
                const active = t === highlightTier;
                return (
                  <th
                    key={t}
                    className={`py-2 px-3 text-center align-bottom ${
                      active ? "bg-[#eaf4fb] rounded-t-lg" : ""
                    }`}
                  >
                    <div
                      className={`font-semibold ${
                        active ? "text-[#1A5276]" : "text-gray-700"
                      }`}
                    >
                      {TIER_LABEL[t]}
                    </div>
                    <div className="text-xs font-normal text-gray-500 mt-0.5">
                      {TIER_PRICE[t]}
                    </div>
                    {active && (
                      <div className="mt-1 inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#2E86C1] text-white uppercase tracking-wide">
                        {isTrial ? "Trial" : "Aktuell"}
                      </div>
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {FEATURE_ROWS.map((row) => (
              <tr key={row.cap} className="border-t border-gray-100">
                <td className="py-2 pr-4 text-gray-700">{row.label}</td>
                {PURCHASABLE_TIERS.map((t) => {
                  const active = t === highlightTier;
                  const included = TIER_CAPABILITIES[t].includes(row.cap);
                  return (
                    <td
                      key={t}
                      className={`py-2 px-3 ${active ? "bg-[#eaf4fb]/60" : ""}`}
                    >
                      {included ? <Check /> : <Dash />}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex flex-col sm:flex-row sm:items-center gap-3 pt-1">
        <a
          href={mailtoHref}
          className="inline-flex items-center gap-2 px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 10l7-7m0 0l7 7m-7-7v18" />
          </svg>
          Tarif upgraden
        </a>
        <span className="text-xs text-gray-400">
          Der Upgrade-Wunsch wird per E-Mail an den Support gesendet. Keine
          Zahlung im Tool.
        </span>
      </div>
    </div>
  );
}
