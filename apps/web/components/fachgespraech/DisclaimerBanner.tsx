"use client";

import { Alert } from "@/components/ui";

/**
 * Dauerhaft sichtbarer Übungs-Disclaimer (Spec §12, höchstes Risiko: Falsch-grün).
 * Macht unmissverständlich klar, dass dies ein Trainings-Werkzeug ist und keine
 * Prüfung/Beratung ersetzt.
 */
export function DisclaimerBanner({ text }: { text?: string }) {
  const fallback =
    "Übungs- und Vorbereitungshilfe — ersetzt keine echte Prüfung, keine Beratung " +
    "und keine Rechtsberatung. Die Einschätzungen sind kein Nachweis der Prüfungsreife.";
  return (
    <Alert tone="warning" title="Trainings-Werkzeug">
      {text || fallback}
    </Alert>
  );
}
