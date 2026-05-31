/**
 * Profil-First-Wizard-Route (Issue #251).
 *
 * /onboarding/profil — geführter Wizard zum Befüllen der 37 Org-Profil-Felder
 * (Single Source of Truth für AtlasFilter & InferenceEngine).
 */
"use client";

import Link from "next/link";
import { PageHeader } from "@/components/ui";
import { ProfilWizard } from "@/components/onboarding/ProfilWizard";

export default function ProfilWizardPage() {
  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Profil-Wizard"
        description="Beantworten Sie ein paar Fragen zu Ihrer Organisation — daraus leiten wir die für Sie relevanten Pflichten ab."
      />
      {/* Issue #256: dezenter Cross-Link in Amber-Petrol — Express-Modus fuer
          Morgen-Pruefung. Kein Block, kein Banner — bewusst klein, damit der
          Drip-Default des Normal-Wizards visuell die Hauptroute bleibt. */}
      <div className="mb-4 flex items-center gap-2 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-petrol-800">
        <span aria-hidden>⚡</span>
        <span>Morgen Pruefung?</span>
        <Link
          href="/onboarding/express"
          className="font-semibold underline underline-offset-2 text-petrol-700 hover:text-petrol-900"
        >
          Express-Setup starten
        </Link>
      </div>
      <ProfilWizard />
    </div>
  );
}
