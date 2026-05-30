"use client";

/**
 * SealVerifyBadge — Client-Subkomponente der öffentlichen Siegel-Seite (#226).
 *
 * Reine UX-Spielerei: kurze Verifikations-Animation beim Mount (kleines
 * "Prüfen…" → ✓ Geprüft). Bewusst optional — die eigentliche Aussage rendert
 * der Server (SEO/OG). Daher hier nur eine schmale Insel an interaktivem JS,
 * sodass die Seite ohne JS trotzdem vollständig nutzbar bleibt.
 */

import { useEffect, useState } from "react";

interface Props {
  valid: boolean;
}

export function SealVerifyBadge({ valid }: Props) {
  // Nach JS-Hydratation: erst "Prüfen…" zeigen, kurz später den finalen Zustand.
  // Wer kein JS hat, sieht direkt den final-bestätigenden Badge (siehe <noscript>-Pfad
  // in der Server-Page) — die Animation ist nur Zucker, nicht inhaltlich notwendig.
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const t = setTimeout(() => setChecking(false), 600);
    return () => clearTimeout(t);
  }, []);

  if (checking) {
    return (
      <div className="mx-auto mb-3 inline-flex items-center gap-1.5 rounded-full bg-gray-100 px-3 py-1 text-sm font-medium text-gray-600">
        <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-gray-300 border-t-petrol-700" />
        Siegel wird geprüft …
      </div>
    );
  }

  if (valid) {
    return (
      <div className="mx-auto mb-3 inline-flex items-center gap-1.5 rounded-full bg-ampel-gruen px-3 py-1 text-sm font-semibold text-white transition-opacity duration-300">
        ✓ Geprüft
      </div>
    );
  }

  return (
    <div className="mx-auto mb-3 inline-flex items-center gap-1.5 rounded-full bg-gray-200 px-3 py-1 text-sm font-medium text-gray-600">
      Nicht verifiziert
    </div>
  );
}
