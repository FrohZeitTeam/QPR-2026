/**
 * Shared constants for the documents module.
 */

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

export const QB_LABELS: Record<string, string> = {
  QB1: "QB 1 – Mobilität",
  QB2: "QB 2 – Kognition",
  QB3: "QB 3 – Verhaltensauffälligkeiten",
  QB4: "QB 4 – Selbstversorgung",
  QB5: "QB 5 – Behandlungspflege",
};

export const QB_OPTIONS = [
  { value: "QB1", label: "QB 1" },
  { value: "QB2", label: "QB 2" },
  { value: "QB3", label: "QB 3" },
  { value: "QB4", label: "QB 4" },
  { value: "QB5", label: "QB 5" },
];
