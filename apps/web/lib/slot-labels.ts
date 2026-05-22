/**
 * Zentrale Labels und Farb-Mappings für das Mappen-Soll-Slot-Modell.
 * Einzige Quelle der Wahrheit für die Darstellung von Slot-Status und -Art.
 */

import type { SlotStatus, SlotKind, DocStatus } from "@/lib/types";

// ─── Slot-Status ───────────────────────────────────────────────────────────────

interface SlotStatusConfig {
  label: string;
  /** Farbe der Status-Ampel (Tailwind-Klasse für den Punkt). */
  dotClass: string;
  /** Hintergrund-/Textklassen für ein Status-Badge. */
  badgeClass: string;
}

export const SLOT_STATUS_CONFIG: Record<SlotStatus, SlotStatusConfig> = {
  freigegeben: {
    label: "Freigegeben",
    dotClass: "bg-[#2E8B57]",
    badgeClass: "bg-green-100 text-green-800",
  },
  laeuft_ab: {
    label: "Läuft ab",
    dotClass: "bg-[#C6892A]",
    badgeClass: "bg-yellow-100 text-yellow-800",
  },
  eigendokument: {
    label: "Eigendokument",
    dotClass: "bg-[#2E86C1]",
    badgeClass: "bg-blue-100 text-blue-800",
  },
  entwurf: {
    label: "Entwurf",
    dotClass: "bg-gray-400",
    badgeClass: "bg-gray-100 text-gray-700",
  },
  abgelaufen: {
    label: "Abgelaufen",
    dotClass: "bg-[#B5341E]",
    badgeClass: "bg-red-100 text-red-800",
  },
  leer: {
    label: "Leer",
    dotClass: "bg-gray-300",
    badgeClass: "bg-gray-100 text-gray-500",
  },
  nicht_erforderlich: {
    label: "Nicht erforderlich",
    dotClass: "bg-gray-200",
    badgeClass: "bg-gray-50 text-gray-400",
  },
};

const SLOT_STATUS_FALLBACK: SlotStatusConfig = {
  label: "Unbekannt",
  dotClass: "bg-gray-300",
  badgeClass: "bg-gray-100 text-gray-500",
};

export function slotStatusConfig(status: string): SlotStatusConfig {
  return SLOT_STATUS_CONFIG[status as SlotStatus] ?? SLOT_STATUS_FALLBACK;
}

export function slotStatusLabel(status: string): string {
  return slotStatusConfig(status).label;
}

// ─── Slot-Art ──────────────────────────────────────────────────────────────────

export const SLOT_KIND_LABELS: Record<SlotKind, string> = {
  dokument: "Dokument",
  praxisnachweis: "Praxisnachweis",
};

export function slotKindLabel(kind: string): string {
  return SLOT_KIND_LABELS[kind as SlotKind] ?? kind;
}

// ─── Dokument-Status (innerhalb eines Slots) ──────────────────────────────────

/** Lesbare Bezeichnungen für doc_status der Slot-Dokumente. */
export const DOC_STATUS_LABELS: Record<string, string> = {
  entwurf: "Entwurf",
  eigendokument: "Eigendokument",
  freigegeben: "Freigegeben",
  laeuft_ab: "Läuft ab",
  abgelaufen: "Abgelaufen",
};

export function docStatusLabel(status: string): string {
  return DOC_STATUS_LABELS[status] ?? status;
}

// ─── Dokument-Lebenszyklus-Status (Phase 2) ───────────────────────────────────

interface DocLifecycleConfig {
  label: string;
  /** Hintergrund-/Textklassen für ein Status-Badge. */
  badgeClass: string;
}

/**
 * Farb-/Label-Mapping für den Lebenszyklus-Status eines Dokuments.
 * entwurf=grau, in_pruefung=blau, freigegeben=grün, abgelaufen=rot, archiviert=neutral.
 */
export const DOC_LIFECYCLE_CONFIG: Record<DocStatus, DocLifecycleConfig> = {
  entwurf: {
    label: "Entwurf",
    badgeClass: "bg-gray-100 text-gray-700 border border-gray-200",
  },
  in_pruefung: {
    label: "In Prüfung",
    badgeClass: "bg-blue-100 text-blue-800 border border-blue-200",
  },
  freigegeben: {
    label: "Freigegeben",
    badgeClass: "bg-green-100 text-green-800 border border-green-200",
  },
  abgelaufen: {
    label: "Abgelaufen",
    badgeClass: "bg-red-100 text-red-800 border border-red-200",
  },
  archiviert: {
    label: "Archiviert",
    badgeClass: "bg-gray-50 text-gray-400 border border-gray-200",
  },
};

export function docLifecycleConfig(status: string): DocLifecycleConfig {
  const direct = DOC_LIFECYCLE_CONFIG[status as DocStatus];
  if (direct) return direct;
  // Fallback: Slot-flavoured Status (z. B. "eigendokument", "laeuft_ab")
  // sinnvoll abbilden statt „Unbekannt" anzuzeigen.
  const slotCfg = SLOT_STATUS_CONFIG[status as SlotStatus];
  if (slotCfg) {
    return { label: slotCfg.label, badgeClass: slotCfg.badgeClass };
  }
  return {
    label: DOC_STATUS_LABELS[status] ?? status,
    badgeClass: "bg-gray-100 text-gray-500 border border-gray-200",
  };
}

export function docLifecycleLabel(status: string): string {
  return docLifecycleConfig(status).label;
}
