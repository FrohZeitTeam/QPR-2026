// Gemeinsame Schritt-/Narrations-Definition für Aufnahme (record.mjs),
// Vertonung (tts.mjs) und Mux (mux.mjs).
//
// Jeder Schritt: id, caption (kurze Einblendung), narration (Voiceover-Text).
// Die eigentliche Navigation/Aktion steht in record.mjs (per id).

export const BASE = process.env.DEMO_BASE || "https://qpr.froehlichdienste.de";

export const STEPS = [
  {
    id: "intro",
    caption: "QPR-2026 — bereit für die MD-Qualitätsprüfung",
    narration:
      "QPR 2026 macht ambulante Pflege- und Betreuungsdienste fit für die neue Qualitätsprüfung des Medizinischen Dienstes ab Juli 2026.",
  },
  {
    id: "login",
    caption: "Anmelden",
    narration:
      "Nach der kostenlosen Registrierung melden Sie sich an — vierzehn Tage voller Zugang, ohne Kreditkarte.",
  },
  {
    id: "dashboard",
    caption: "Ihr Überblick — alle Qualitätsbereiche auf einen Blick",
    narration:
      "Das Dashboard zeigt Ihren Bearbeitungsstand und für jeden der fünf Qualitätsbereiche eine klare Ampel.",
  },
  {
    id: "readiness",
    caption: "Bestandsaufnahme statt Selbst-Audit",
    narration:
      "In der geführten Bestandsaufnahme beantworten Sie einfache Fragen. QPR 2026 erkennt daraus, wo Sie stehen — fachlich fundiert und ehrlich.",
  },
  {
    id: "massnahmen",
    caption: "Konkreter Maßnahmenplan",
    narration:
      "Zu jeder Lücke erhalten Sie einen priorisierten Maßnahmenplan mit passenden Vorlagen — Sie wissen genau, was zu tun ist.",
  },
  {
    id: "mappe",
    caption: "Prüfungsmappe — prüffertig strukturiert",
    narration:
      "Ihre Nachweise sammeln Sie in der Prüfungsmappe, sortiert nach Qualitätsbereich — am Ende exportieren Sie alles prüffertig als Mappe.",
  },
  {
    id: "siegel",
    caption: "Ihr sichtbarer Nachweis: das QM-Prüfsiegel",
    narration:
      "Sind Sie vorbereitet, schalten wir Ihr Prüfsiegel frei — verifizierbar per Link, für Website und Angehörigengespräch.",
  },
  {
    id: "outro",
    caption: "Jetzt kostenlos prüfen — qpr.froehlichdienste.de",
    narration:
      "Starten Sie jetzt kostenlos auf qpr punkt froehlichdienste punkt de und gehen Sie sicher in die Prüfung.",
  },
];

// Mindest-Anzeigedauer je Schritt (ms), falls die Vertonung kürzer ist.
export const MIN_STEP_MS = 3500;
// Pause nach jedem Voiceover-Clip (ms).
export const GAP_MS = 700;
