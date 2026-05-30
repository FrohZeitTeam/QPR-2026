"use client";

/**
 * Deep-Link-Redirect: /readiness/{token}/qb/{QB_KEY}
 *
 * Löst Issue #41: Browser-Back und direkte Links auf einen QB-Anker führten
 * zu 404. Diese Route fängt solche Links ab und leitet clientseitig zur
 * Bestandsaufnahme-Seite weiter, wobei der Hash-Anker (#qb-{key}) gesetzt wird,
 * damit der richtige Qualitätsbereich geöffnet wird.
 */

import { useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { Spinner } from "@/components/ui";
import { useUnsavedChangesWarning } from "@/hooks/useUnsavedChangesWarning";

export default function QbDeepLinkRedirect() {
  const params = useParams();
  const router = useRouter();

  const id = params.id ? String(params.id) : "";
  const qb_key = params.qb_key ? String(params.qb_key) : "";

  // Issue #234: rein-redirektive Seite — kein Formular, daher fix `false`.
  // Hook bleibt eingebaut, damit Verhalten konsistent ist, falls hier später
  // Inhalte/Formulareingaben gerendert werden.
  const guard = useUnsavedChangesWarning(false);

  useEffect(() => {
    if (!id) return;
    const target = `/readiness/${id}/bestandsaufnahme${qb_key ? `#qb-${qb_key}` : ""}`;
    router.replace(target);
  }, [id, qb_key, router]);

  return (
    <div className="flex items-center justify-center h-64 text-petrol-600">
      {guard.modal}
      <Spinner size={32} />
    </div>
  );
}
