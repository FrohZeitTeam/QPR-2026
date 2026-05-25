// Labels + Optionen für das Fall-/Plausibilitäts-Modul (Projekt P3, R2).
import type {
  CaseHkpAufwand,
  CaseKognition,
  CaseMobilitaet,
  CaseSchwere,
  CaseSignal,
  GliedIntern,
} from "@/lib/types";

export const MOBILITAET_OPTIONS: { value: CaseMobilitaet; label: string }[] = [
  { value: "mobil", label: "Mobil" },
  { value: "eingeschr", label: "Eingeschränkt mobil" },
  { value: "immobil", label: "Immobil" },
];

export const KOGNITION_OPTIONS: { value: CaseKognition; label: string }[] = [
  { value: "unauffaellig", label: "Unauffällig" },
  { value: "leicht_mittel", label: "Leicht bis mittel" },
  { value: "schwer", label: "Schwer" },
];

export const HKP_OPTIONS: { value: CaseHkpAufwand; label: string }[] = [
  { value: "keiner", label: "Kein HKP-Aufwand" },
  { value: "gering", label: "Geringer HKP-Aufwand" },
  { value: "hoch", label: "Hoher HKP-Aufwand" },
];

// Die fünf internen Kettenglieder (qb2.md §0).
export const GLIEDER: { key: GliedIntern; label: string }[] = [
  { key: "bedarf", label: "Bedarf" },
  { key: "planung", label: "Planung" },
  { key: "durchfuehrung", label: "Durchführung" },
  { key: "wirksamkeit", label: "Wirksamkeit" },
  { key: "nachsteuerung", label: "Nachsteuerung" },
];

export const SIGNAL_OPTIONS: { value: CaseSignal; label: string }[] = [
  { value: "stark", label: "Stark (belegt)" },
  { value: "teil", label: "Teilweise" },
  { value: "offen", label: "Offen (Lücke)" },
  { value: "nz", label: "Nicht zutreffend" },
];

// Signal → Tailwind-Farbklassen für die Ampel-Punkte der Kette.
export const SIGNAL_DOT: Record<CaseSignal, string> = {
  stark: "bg-green-500",
  teil: "bg-yellow-400",
  offen: "bg-red-500",
  nz: "bg-gray-300",
};

export const SIGNAL_LABEL: Record<CaseSignal, string> = {
  stark: "Stark",
  teil: "Teilweise",
  offen: "Offen",
  nz: "Nicht zutreffend",
};

export const SCHWERE_LABEL: Record<CaseSchwere, string> = {
  hinweis: "Hinweis",
  risiko: "Risiko",
  schwer: "Schwer (D-Verdacht)",
};

export const SCHWERE_TONE: Record<CaseSchwere, "yellow" | "orange" | "red"> = {
  hinweis: "yellow",
  risiko: "orange",
  schwer: "red",
};

// Ampel → Farbklasse + Label (Selbsteinschätzung, keine MD-Note).
export const AMPEL_DOT: Record<string, string> = {
  gruen: "bg-green-500",
  gelb: "bg-yellow-400",
  rot: "bg-red-500",
  grau: "bg-gray-300",
  "n/a": "bg-gray-300",
};

export const AMPEL_LABEL: Record<string, string> = {
  gruen: "Bereit",
  gelb: "In Arbeit",
  rot: "Handlungsbedarf",
  grau: "Neutral / beschreibend",
};
