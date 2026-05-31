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
import type { PflichtStatus } from "@/hooks/useAtlasPflichten";

const TONE: Record<PflichtStatus, BadgeTone> = {
  erfuellt: "green",
  erforderlich: "red",
  anlassbezogen: "yellow",
  "in-arbeit": "petrol",
  "klaerung-noetig": "orange",
  "nicht-erforderlich": "gray",
};

const LABEL: Record<PflichtStatus, string> = {
  erfuellt: "Erfüllt",
  erforderlich: "Erforderlich",
  anlassbezogen: "Anlassbezogen",
  "in-arbeit": "In Arbeit",
  "klaerung-noetig": "Klärung nötig",
  "nicht-erforderlich": "Nicht erforderlich",
};

export const STATUS_OPTIONS: PflichtStatus[] = [
  "erforderlich",
  "in-arbeit",
  "erfuellt",
  "klaerung-noetig",
  "anlassbezogen",
  "nicht-erforderlich",
];

export function StatusBadge({ status }: { status: PflichtStatus | null }) {
  if (status === null) {
    return <Badge tone="gray">Noch nicht bewertet</Badge>;
  }
  return (
    <Badge tone={TONE[status]} dot>
      {LABEL[status]}
    </Badge>
  );
}

export function statusLabel(status: PflichtStatus): string {
  return LABEL[status];
}
