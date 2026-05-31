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

import { PageHeader } from "@/components/ui";
import { ExpressWizard } from "@/components/onboarding/ExpressWizard";

export default function OnboardingExpressPage() {
  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Express: Morgen-Pruefung"
        description="In 15-20 Minuten zum Tier-A-bestaetigten Stand — ohne den vollen Profil-Wizard."
      />
      <ExpressWizard />
    </div>
  );
}
