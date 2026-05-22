/**
 * Shared constants for the documents module.
 */

import { QB_LABELS as QB_LABELS_CENTRAL } from "@/lib/qb-labels";

export const DOC_TYPE_LABELS: Record<string, string> = {
  qm_handbuch: "QM-Handbuch",
  hygieneplan: "Hygieneplan",
  dienstplan: "Dienstplan",
  fortbildungsnachweis: "Fortbildungsnachweis",
  pflegevertrag: "Pflegevertrag",
  pflegekonzept: "Pflegekonzept",
  beschwerdemanagement: "Beschwerdemanagement",
  risikomanagement: "Risikomanagement",
  sonstiges: "Sonstiges",
};

export const DOC_TYPE_OPTIONS = Object.entries(DOC_TYPE_LABELS).map(
  ([value, label]) => ({ value, label })
);

/** Re-export der zentralen QB-Labels für Abwärtskompatibilität. */
export const QB_LABELS: Record<string, string> = QB_LABELS_CENTRAL;

export const QB_OPTIONS = Object.entries(QB_LABELS_CENTRAL).map(
  ([value, label]) => ({ value, label })
);
