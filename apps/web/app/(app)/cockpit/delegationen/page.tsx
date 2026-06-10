/**
 * Cockpit-Delegationen-Seite (Issue #260).
 *
 * Listet alle Pflicht-Delegationen der Org (Self-Service-Upload-Links an
 * Mitarbeitende). QMB/Inhaber sehen offene/hochgeladene Einträge und
 * können direkt aus der Liste freigeben.
 */

import { DelegationListe } from "@/components/cockpit/DelegationListe";
import { PageHeader } from "@/components/ui";

export const metadata = {
  title: "Delegationen – QM-Cockpit",
  description:
    "Pflicht-Nachweise an Mitarbeitende delegieren: Upload-Link verschicken, Eingänge prüfen, freigeben.",
};

export default function CockpitDelegationenPage() {
  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader
        title="Delegationen"
        description="Nachweise direkt von Mitarbeitenden einsammeln: Sie verschicken einen Upload-Link, prüfen den Eingang und geben frei — ohne E-Mail-Pingpong."
      />
      <DelegationListe />
    </div>
  );
}
