/**
 * MD-Sprint-Onboarding-Route (Issue #279).
 *
 * /onboarding/md-sprint — 30-Tage-MD-Sprint-Pfad fuer User, die in der
 * verbleibenden Zeit bis zur MD-Pruefung NUR die MD-relevanten Pflichten
 * vorbereiten wollen. Im Wesentlichen ein Filter auf den Express-Pfad:
 * GET /api/cockpit/atlas/relevante-pflichten?nur_md=true liefert
 * ausschliesslich Pflichten mit md_qpr_aspekt.betrifft-Eintrag.
 *
 * Drei parallele Onboarding-Pfade — keiner ersetzt den anderen:
 *   /onboarding/profil    — voller Wizard, Drip-Inferenz, alle Pflichten
 *   /onboarding/express   — Schnellpfad Tier-A fuer Morgen-Pruefung
 *   /onboarding/md-sprint — MD-Pruefset, fokussiert auf MD-Pruefliste
 */
"use client";

import { PageHeader } from "@/components/ui";
import { MdSprintWizard } from "@/components/onboarding/MdSprintWizard";

export default function OnboardingMdSprintPage() {
  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="MD-Pruefungs-Sprint - die Pflichten die der MD wahrscheinlich sehen will"
        description="30-Tage-Sprint zur MD-Qualitaetspruefung. Fokus auf md_qpr_aspekt-Pflichten — die Teilmenge der QPR-2026, die der Medizinische Dienst aktiv prueft."
      />
      <MdSprintWizard />
    </div>
  );
}
