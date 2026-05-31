/**
 * Profil-First-Wizard-Route (Issue #251).
 *
 * /onboarding/profil — geführter Wizard zum Befüllen der 37 Org-Profil-Felder
 * (Single Source of Truth für AtlasFilter & InferenceEngine).
 */
"use client";

import { PageHeader } from "@/components/ui";
import { ProfilWizard } from "@/components/onboarding/ProfilWizard";

export default function ProfilWizardPage() {
  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Profil-Wizard"
        description="Beantworten Sie ein paar Fragen zu Ihrer Organisation — daraus leiten wir die für Sie relevanten Pflichten ab."
      />
      <ProfilWizard />
    </div>
  );
}
