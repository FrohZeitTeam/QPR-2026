/**
 * Typen fuer den Weiterbildungs-Tracker (Issue #275).
 *
 * Liegt in einer separaten Datei, damit Parallel-Edits an ``lib/types.ts``
 * (andere Issues) nicht konfliktieren.
 */

export type WeiterbildungsTyp =
  | "erste-hilfe"
  | "hygiene"
  | "brandschutz"
  | "datenschutz"
  | "sonstige";

export interface Weiterbildung {
  id: number;
  org_id: number;
  mitarbeiter_id: number;
  weiterbildungs_typ: WeiterbildungsTyp;
  absolviert_am: string; // ISO date
  gueltig_bis: string;   // ISO date
  nachweis_datei_url: string | null;
  notiz: string | null;
  created_at: string;
  updated_at: string;
}

export interface WeiterbildungAlert {
  id: number;
  mitarbeiter_id: number;
  mitarbeiter_name: string;
  weiterbildungs_typ: WeiterbildungsTyp;
  gueltig_bis: string;
  tage_verbleibend: number;
}

export const WEITERBILDUNGS_TYP_LABELS: Record<WeiterbildungsTyp, string> = {
  "erste-hilfe": "Erste-Hilfe-Kurs",
  hygiene: "Hygiene-Schulung",
  brandschutz: "Brandschutz-Unterweisung",
  datenschutz: "Datenschutz",
  sonstige: "Sonstige",
};
