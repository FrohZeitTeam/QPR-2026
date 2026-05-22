/**
 * Shared constants for the events module.
 */

import type { EventType, SeverityType, EventStatusType } from "@/lib/types";
import { QB_LABELS as QB_LABELS_CENTRAL } from "@/lib/qb-labels";

export const EVENT_TYPE_LABELS: Record<EventType, string> = {
  sturz: "Sturz",
  beschwerde: "Beschwerde",
  gewalt_vernachlaessigung: "Gewalt / Vernachlässigung",
  medikationsfehler: "Medikationsfehler",
  dekubitus: "Dekubitus",
  infektion: "Infektion",
  beinahe_ereignis: "Beinahe-Ereignis",
  sonstiges: "Sonstiges",
};

export const EVENT_TYPE_OPTIONS = (
  Object.entries(EVENT_TYPE_LABELS) as [EventType, string][]
).map(([value, label]) => ({ value, label }));

export const SEVERITY_LABELS: Record<SeverityType, string> = {
  niedrig: "Niedrig",
  mittel: "Mittel",
  hoch: "Hoch",
  kritisch: "Kritisch",
};

export const SEVERITY_OPTIONS = (
  Object.entries(SEVERITY_LABELS) as [SeverityType, string][]
).map(([value, label]) => ({ value, label }));

export const STATUS_LABELS: Record<EventStatusType, string> = {
  offen: "Offen",
  in_bearbeitung: "In Bearbeitung",
  erledigt: "Erledigt",
};

export const STATUS_OPTIONS = (
  Object.entries(STATUS_LABELS) as [EventStatusType, string][]
).map(([value, label]) => ({ value, label }));

export const QB_OPTIONS = Object.entries(QB_LABELS_CENTRAL).map(
  ([value, label]) => ({ value, label })
);
