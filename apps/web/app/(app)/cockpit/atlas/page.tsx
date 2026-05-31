/**
 * Cockpit-Pflichten-Seite (Issues #257 + #253 + #254 + #259).
 *
 * Bewusst eigener Pfad /cockpit/atlas (statt Tab-Switch im bestehenden
 * /cockpit/heute) gewählt: das Pflichten-Cockpit hat genug Eigenstand
 * (Filter, Drip, Override, History), dass es eine eigene Route verdient —
 * verlinkbar, browserisch zurück-fähig, kein Tab-State-Bug.
 */
import { Suspense } from "react";
import { PflichtenDashboard } from "@/components/cockpit/PflichtenDashboard";

export const metadata = {
  title: "Pflichten-Cockpit",
};

export default function CockpitAtlasPage() {
  return (
    <div className="mx-auto max-w-6xl">
      {/* Suspense erforderlich, weil PflichtenDashboard intern useSearchParams
          nutzt (Issue #261 Rollen-Filter im Query-String). Next 14 bailt sonst
          den kompletten Pfad auf Client-Rendering aus. */}
      <Suspense fallback={null}>
        <PflichtenDashboard />
      </Suspense>
    </div>
  );
}
