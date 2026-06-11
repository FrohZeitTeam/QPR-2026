"use client";

/**
 * /cockpit/branding — Org-Branding-Konfiguration (Issue #264).
 *
 * Eigene Route (statt Konto-Tab), damit der Admin gezielt linken kann
 * (Onboarding-Coach, Drip-Mails) und die Branding-Voransicht echten
 * Platz bekommt.
 *
 * Schreib-Zugriff nur für Inhaber:innen — wird auch im Backend erzwungen
 * (require_role("inhaber")). UI deaktiviert die Felder für QMB/Pflegekraft,
 * GET-Lesen ist für alle Mitglieder offen.
 */

import { useAuth } from "@/lib/auth-context";
import { PageHeader } from "@/components/ui";
import { BrandingForm } from "@/components/cockpit/BrandingForm";

export default function CockpitBrandingPage() {
  const { user } = useAuth();
  const canEdit = user?.role === "inhaber";

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader
        title="Branding"
        description="Logo, Farben und Texte pro Organisation. Ihr Logo erscheint im Cockpit und im Briefkopf aller generierten Dokumente (PDFs, Urkunden, Prüfungsmappe)."
      />
      {!canEdit && (
        <p className="text-sm text-gray-500">
          Nur Inhaber:innen können das Branding ändern. Sie sehen die aktuelle
          Konfiguration nur lesend.
        </p>
      )}
      <BrandingForm canEdit={canEdit} />
    </div>
  );
}
