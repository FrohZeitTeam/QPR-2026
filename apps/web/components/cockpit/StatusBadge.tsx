"use client";

/**
 * Atlas-StatusBadge — farb-codiert die 6 Status + null.
 *
 * Farbcode steckt mit der Backend-Schema-Logik im Sync:
 *   erfuellt              → grün
 *   erforderlich          → rot   (offen, fällig)
 *   anlassbezogen         → gelb  (passiv, wartet auf Auslöser)
 *   in-arbeit             → petrol
 *   klaerung-noetig       → orange (Profil-Lücke / Entscheidung steht aus)
 *   nicht-erforderlich    → grau  (vom Atlas-Filter oder User ausgeschlossen)
 *   null                  → grau  ("noch nicht bewertet")
 */

import { Badge, type BadgeTone } from "@/components/ui";
import type { PflichtStatus, PflichtStatusRead } from "@/hooks/useAtlasPflichten";

const TONE: Record<string, BadgeTone> = {
  erfuellt: "green",
  erforderlich: "red",
  anlassbezogen: "yellow",
  "in-arbeit": "petrol",
  "klaerung-noetig": "orange",
  "nicht-erforderlich": "gray",
  // Inferenz-Vorschläge (read-only, kein Override-Wert):
  "vermutlich-erforderlich": "yellow",
  "anlassbezogen-spaeter": "yellow",
};

const LABEL: Record<string, string> = {
  erfuellt: "Erfüllt",
  erforderlich: "Erforderlich",
  anlassbezogen: "Anlassbezogen",
  "in-arbeit": "In Arbeit",
  "klaerung-noetig": "Klärung nötig",
  "nicht-erforderlich": "Nicht erforderlich",
  "vermutlich-erforderlich": "Vermutlich erforderlich",
  "anlassbezogen-spaeter": "Anlassbezogen (später)",
};

export const STATUS_OPTIONS: PflichtStatus[] = [
  "erforderlich",
  "in-arbeit",
  "erfuellt",
  "klaerung-noetig",
  "anlassbezogen",
  "nicht-erforderlich",
];

export function StatusBadge({ status }: { status: PflichtStatusRead | null }) {
  if (status === null) {
    return <Badge tone="gray">Noch nicht bewertet</Badge>;
  }
  // Unbekannte (künftige) Backend-Werte neutral rendern statt crashen.
  return (
    <Badge tone={TONE[status] ?? "gray"} dot>
      {LABEL[status] ?? status}
    </Badge>
  );
}

export function statusLabel(status: PflichtStatusRead): string {
  return LABEL[status] ?? status;
}
