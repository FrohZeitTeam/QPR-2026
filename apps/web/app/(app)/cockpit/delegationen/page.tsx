/**
 * Cockpit-Delegationen-Seite (Issue #260).
 *
 * Listet alle Pflicht-Delegationen der Org (Self-Service-Upload-Links an
 * Mitarbeitende). QMB/Inhaber sehen offene/hochgeladene Eintraege und
 * koennen direkt aus der Liste freigeben.
 */

import { DelegationListe } from "@/components/cockpit/DelegationListe";

export const metadata = {
  title: "Pflicht-Delegationen",
};

export default function CockpitDelegationenPage() {
  return (
    <div className="mx-auto max-w-4xl py-4">
      <DelegationListe />
    </div>
  );
}
