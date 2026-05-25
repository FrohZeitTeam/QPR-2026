// Gemeinsame Schritt-/Narrations-Definition für Aufnahme (record.mjs),
// Vertonung (tts*.mjs) und Mux (mux.mjs).
//
// Überarbeitet nach Testnutzer-Feedback: kürzer, Need/Problem zuerst (öffentliche
// MD-Bewertung), neue Bestandsaufnahme (nicht die klassische), mit Auto-Scrollen.

export const BASE = process.env.DEMO_BASE || "https://qpr.froehlichdienste.de";

export const STEPS = [
  {
    id: "intro",
    caption: "Ab 1. Juli 2026: Die MD-Prüfung wird strenger — und öffentlich",
    narration:
      "Ab Juli 2026 prüft der Medizinische Dienst strenger — mit A bis D. Und die Ergebnisse werden veröffentlicht: schlechte Bewertungen sehen Angehörige sofort online.",
    scroll: false,
  },
  {
    id: "dashboard",
    caption: "QPR-2026 zeigt vorher, wo Sie stehen — eine Ampel je Qualitätsbereich",
    narration:
      "QPR 2026 zeigt Ihnen vorher, wo Sie stehen — für jeden der fünf Qualitätsbereiche eine ehrliche Ampel auf einen Blick.",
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
    id: "ereignislog",
    caption: "Vorfälle festhalten — pseudonym, ohne Namen",
    narration:
      "Stürze, Beschwerden oder besondere Vorfälle halten Sie hier mit wenigen Klicks fest — pseudonym, also ohne Namen. Nach der neuen QPR sollte das ab sofort so laufen: lückenlos und nachvollziehbar.",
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
