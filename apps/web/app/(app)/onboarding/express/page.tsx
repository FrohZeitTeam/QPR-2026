/**
 * Express-Modus „Morgen-Pruefung" (Issue #256).
 *
 * /onboarding/express — pragmatischer Schnellpfad fuer Inhaber, die in 15-20
 * Minuten einen MD-Audit-Stand aufbauen wollen, ohne durch alle 6 Schritte des
 * Normal-Wizards zu klicken und ohne Drip-Inferenz abzuwarten.
 *
 * 3 Phasen:
 *   1. Express-Stammdaten (~7 Pflichtfelder mit express:true Marker)
 *   2. Inferenz-Lauf (POST /api/cockpit/atlas/inferenz-run)
 *   3. Tier-A-Bulk-Bestaetigung (priorisiert nach Sanktionsrisiko)
 *
 * Der Normal-Wizard /onboarding/profil bleibt unveraendert verfuegbar — Express
 * ist ein zweiter Pfad, kein Ersatz.
 */
"use client";

import Link from "next/link";
import { PageHeader } from "@/components/ui";
import { ExpressWizard } from "@/components/onboarding/ExpressWizard";

export default function OnboardingExpressPage() {
  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Express: Morgen ist Prüfung"
        description="In 15-20 Minuten zum Tier-A-bestätigten Stand — ohne den vollen Profil-Wizard."
      />
      {/* Issue #279: Cross-Link zum MD-Sprint — fuer User die nicht eine
          beliebige Pruefung morgen haben, sondern gezielt den MD-Pruefset
          vorbereiten wollen. Bewusst dezent unter dem Header. */}
      <div className="mb-4 flex items-center gap-2 rounded-md border border-petrol-200 bg-petrol-50 px-3 py-2 text-sm text-petrol-800">
        <span aria-hidden>🩺</span>
        <span>Nur die MD-Prüfung vorbereiten?</span>
        <Link
          href="/onboarding/md-sprint"
          className="font-semibold underline underline-offset-2 text-petrol-700 hover:text-petrol-900"
        >
          30-Tage-MD-Sprint starten
        </Link>
      </div>
      <ExpressWizard />
    </div>
  );
}
