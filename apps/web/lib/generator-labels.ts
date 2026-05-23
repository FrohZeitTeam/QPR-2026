/**
 * Zentrale Labels und Hilfstexte für Generator-Vorlagen-Klassifikationen.
 * Einzige Quelle der Wahrheit für alle Komponenten, die Vorlage-Typen anzeigen.
 */

// ─── Klassifikations-Labels ───────────────────────────────────────────────────

/** Nutzerfreundliche Bezeichnungen für technische Klassifikationswerte. */
export const CLASSIFICATION_LABELS: Record<string, string> = {
  TEMPLATE: "Vorlage (sofort)",
  HYBRID: "Vorlage + KI-Text",
  KI: "KI-generiert",
};

/**
 * Gibt das nutzerfreundliche Label für eine Klassifikation zurück.
 * Fällt auf den ursprünglichen Wert zurück, wenn kein Eintrag gefunden wird.
 */
export function classificationLabel(classification: string): string {
  return CLASSIFICATION_LABELS[classification] ?? classification;
}

// ─── Tooltip-Texte ────────────────────────────────────────────────────────────

/** Kurze Erklärungen für den Info-Tooltip je Klassifikation. */
export const CLASSIFICATION_TOOLTIPS: Record<string, string> = {
  TEMPLATE:
    "Diese Vorlage wird direkt aus einem fertigen Muster erstellt – ohne KI-Unterstützung. Sofort nutzbar.",
  HYBRID:
    "Das Grundgerüst stammt aus einer Vorlage; einzelne Textabschnitte werden per KI individualisiert. Erfordert eine aktive KI-Funktion.",
  KI:
    "Der gesamte Inhalt wird per KI generiert. Erfordert eine aktive KI-Funktion. Bitte Ergebnis stets fachlich prüfen.",
};

export function classificationTooltip(classification: string): string {
  return CLASSIFICATION_TOOLTIPS[classification] ?? "";
}

// ─── Nutzerfreundliche 503-Fehlermeldung ──────────────────────────────────────

export const KI_UNAVAILABLE_MESSAGE =
  "Die KI-Funktion ist für Ihren Dienst noch nicht aktiviert. Bitte wenden Sie sich an den Support.";

/**
 * Gibt eine nutzerfreundliche Fehlermeldung für API-Fehler zurück.
 * 402 → Demo-Zeitraum abgelaufen.
 * 503 → einheitliche KI-nicht-aktiviert-Meldung.
 */
export function friendlyGeneratorError(err: unknown): string {
  // Duck-typing to avoid circular deps
  const e = err as { status?: number; detail?: string; message?: string };
  if (e?.status === 402) {
    // Reuse central 402 message from lib/errors
    return "Ihre Testphase ist abgelaufen. Bitte schalten Sie Ihren Vollzugang frei (info@froehlichdienste.de).";
  }
  if (e?.status === 503) {
    return KI_UNAVAILABLE_MESSAGE;
  }
  return e?.detail ?? e?.message ?? "Generierung fehlgeschlagen. Bitte versuchen Sie es erneut.";
}
