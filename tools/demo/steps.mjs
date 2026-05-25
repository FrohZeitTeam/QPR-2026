// Gemeinsame Schritt-/Narrations-Definition für Aufnahme (record.mjs),
// Vertonung (tts*.mjs) und Mux (mux.mjs).
//
// Stand: an die final vom Kunden eingesprochene Bradford-Tonspur angepasst
// (6 Segmente, ohne Ereignislog; narration == gesprochener Wortlaut → saubere
// proportionale Sync bei SINGLE_AUDIO).

export const BASE = process.env.DEMO_BASE || "https://qpr.froehlichdienste.de";

export const STEPS = [
  {
    id: "brand",
    caption: "QPR-2026 — von Fröhlich Dienste",
    narration:
      "Fröhlich Dienste macht ambulante Pflege- und Betreuungsdienste fit für die neue Qualitätsprüfung des Medizinischen Dienstes.",
    scroll: false,
  },
  {
    id: "intro",
    caption: "Ab 1. Juli 2026: Die MD-Prüfung wird strenger — und öffentlich",
    narration:
      "Ab Juli 2026 prüft der Medizinische Dienst strenger — mit den Noten A bis D. Und die Ergebnisse werden veröffentlicht: schlechte Bewertungen sehen Angehörige sofort online.",
    scroll: false,
  },
  {
    id: "dashboard",
    caption: "QPR-2026 zeigt vorher, wo Sie stehen — eine Ampel je Qualitätsbereich",
    narration:
      "QPR 2026 zeigt Ihnen vorher, wo Sie stehen — für jeden der fünf neuen Qualitätsbereiche auf einen Blick.",
    scroll: true,
  },
  {
    id: "bestandsaufnahme",
    caption: "Geführte Bestandsaufnahme → sofort ein konkreter Maßnahmenplan",
    narration:
      "In der geführten Bestandsaufnahme beantworten Sie einfache Fragen, ganz ohne QM-Vorwissen. Zu jeder Lücke erhalten Sie sofort einen konkreten Maßnahmenplan mit passenden Vorlagen.",
    scroll: true,
  },
  {
    id: "mappe",
    caption: "Prüfungsmappe — prüffertig nach Qualitätsbereich sortiert",
    narration:
      "Alle Nachweise sammeln Sie prüffertig in der Prüfungsmappe, sortiert nach Qualitätsbereich und fertig zum Export.",
    scroll: true,
  },
  {
    id: "siegel",
    caption: "QM-Prüfsiegel — Ihr sichtbarer Nachweis nach außen",
    narration:
      "Sind Sie vorbereitet, zeigt Ihr QM-Prüfsiegel das nach außen — verifizierbar per Link, auch für Angehörige.",
    scroll: false,
  },
  {
    id: "outro",
    caption: "Jetzt kostenlos prüfen — qpr.froehlichdienste.de",
    narration:
      "Gehen Sie sicher in die Prüfung. Starten Sie jetzt kostenlos auf qpr.froehlichdienste.de.",
    scroll: false,
  },
];

export const MIN_STEP_MS = 5000;
export const GAP_MS = 700;
