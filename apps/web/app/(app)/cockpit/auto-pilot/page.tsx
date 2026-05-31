/**
 * /cockpit/auto-pilot — Auto-Pilot-Routinen (Issue #273).
 *
 * Server-Component-Wrapper. Die eigentliche Logik (Fetch + Toggles + Run-Now)
 * steckt in der Client-Komponente ``AutoPilotJobsList``, damit wir das Layout
 * (PageHeader) in einer reinen Server-Komponente halten koennen.
 */

import { PageHeader } from "@/components/ui";
import { AutoPilotJobsList } from "@/components/AutoPilotJobsList";

export const dynamic = "force-dynamic";

export default function AutoPilotPage() {
  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <PageHeader
        title="Auto-Pilot"
        description="Wiederkehrende QM-Routinen, die das System fuer Sie automatisch erledigt — z.B. DGUV-Pflicht-Aushaenge jaehrlich generieren und an Ihre QMB schicken."
      />
      <AutoPilotJobsList />
    </div>
  );
}
