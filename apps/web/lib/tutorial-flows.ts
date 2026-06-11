/**
 * Tutorial-Flows für das First-Run-Tutorial.
 *
 * Jeder Flow ist auf einen konkreten Use-Case zugeschnitten und hat eine
 * Start-`route` — der TutorialWizard navigiert dorthin, BEVOR die Tour
 * startet (R16-UX-P0: ohne Navigation fanden die Touren ihre Targets nie
 * und markierten sich still als abgeschlossen). Einzelne Steps können mit
 * einer eigenen `route` weiterspringen.
 *
 * Die `target_selector`-Werte verweisen auf `data-tour`-Attribute in den
 * jeweiligen Pages/Components. Ansprache: Sie-Form (Produktstandard).
 */

export type UseCase =
  | 'md-prep'
  | 'compliance-laufend'
  | 'konkrete-frage'
  | 'vorlagen'
  | 'alles';

export interface TourStep {
  target_selector: string;
  title: string;
  body: string;
  position?: 'top' | 'bottom' | 'left' | 'right';
  route?: string;
}

export interface TutorialFlow {
  name: string;
  route: string;
  steps: TourStep[];
}

export const TUTORIAL_FLOWS: Record<UseCase, TutorialFlow> = {
  'md-prep': {
    name: 'MD-Prüfung vorbereiten',
    route: '/onboarding/md-sprint',
    steps: [
      {
        target_selector: '[data-tour="express-tier-a"]',
        title: 'Die wichtigsten Pflichten zuerst',
        body: 'Bestätigen Sie die hochpriorisierten Pflichten — das deckt den Kern der MD-Prüfung ab.',
        position: 'bottom',
      },
      {
        target_selector: '[data-tour="profil-wizard"]',
        title: 'Profil vervollständigen',
        body: 'Je vollständiger Ihr Profil, desto genauer wissen wir, welche Pflichten für Ihren Dienst gelten.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="mappe-link"]',
        title: 'Mappe öffnen',
        body: 'Hier liegt Ihre MD-Prüfungsmappe — sortierbar, mit Snapshots vor der Prüfung.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="snapshot-btn"]',
        title: 'Snapshot speichern',
        body: 'Frieren Sie vor dem MD-Termin einen Stand ein — so ist belegbar, was wann fertig war.',
        position: 'left',
        route: '/cockpit/mappe',
      },
    ],
  },

  'compliance-laufend': {
    name: 'Laufende Compliance pflegen',
    route: '/onboarding/profil',
    steps: [
      {
        target_selector: '[data-tour="profil-wizard"]',
        title: 'Profil-Wizard',
        body: 'Pflegen Sie Stammdaten, Versorgungsformen und Schwerpunkte — die Basis für alle Empfehlungen.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="inferenz-trigger"]',
        title: 'Pflichten ableiten',
        body: 'Aus Ihrem Profil leiten wir die relevanten Pflichten ab. Starten Sie das neu, sobald sich etwas ändert.',
        position: 'bottom',
      },
      {
        target_selector: '[data-tour="atlas-cockpit-tiles"]',
        title: 'Ihr Pflichten-Cockpit',
        body: 'Die Status-Kacheln zeigen auf einen Blick, welche Bereiche Aufmerksamkeit brauchen.',
        position: 'top',
        route: '/cockpit/atlas',
      },
      {
        target_selector: '[data-tour="mappe-link"]',
        title: 'Mappe als laufende Doku',
        body: 'Legen Sie Nachweise direkt in die Mappe — so ist die Dokumentation immer prüfbereit, nicht nur vor dem MD.',
        position: 'right',
      },
    ],
  },

  'konkrete-frage': {
    name: 'Konkrete Frage stellen',
    route: '/cockpit/chat',
    steps: [
      {
        target_selector: '[data-tour="chat-input"]',
        title: 'Fragen Sie das Cockpit',
        body: 'Tippen Sie Ihre Frage ein oder wählen Sie einen Vorschlag — Antworten sind immer mit Quellen belegt.',
        position: 'top',
      },
      {
        target_selector: '[data-tour="inline-pflicht-card"]',
        title: 'Pflicht im Kontext',
        body: 'Wird eine konkrete Pflicht erkannt, zeigen wir sie direkt mit Status und nächsten Schritten.',
        position: 'left',
      },
      {
        target_selector: '[data-tour="cross-link-readiness"]',
        title: 'Direkt weiterarbeiten',
        body: 'Aus der Antwort springen Sie direkt in Ihre Readiness-Liste und sehen, was noch fehlt.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="pflicht-drawer"]',
        title: 'Pflicht-Details',
        body: 'Im Detail-Bereich finden Sie Vorlagen, Quellen und konkrete Umsetzungs-Hinweise zur Pflicht.',
        position: 'left',
      },
    ],
  },

  vorlagen: {
    name: 'Vorlagen & Dokumente nutzen',
    route: '/dokumente',
    steps: [
      {
        target_selector: '[data-tour="dokumente-tabs"]',
        title: 'Alles unter einem Dach',
        body: 'Geprüfte Vorlagen, eigene Uploads, Mappen-Editor und Generator — hier finden Sie alles.',
        position: 'bottom',
      },
      {
        target_selector: '[data-tour="atlas-vorlagen-download"]',
        title: 'Geprüfte Vorlagen',
        body: 'Juristisch geprüft, versioniert, sofort einsatzbereit — Download als DOCX/PDF mit Ihrem Briefkopf.',
        position: 'top',
      },
      {
        target_selector: '[data-tour="eigene-uploads"]',
        title: 'Eigene Uploads',
        body: 'Laden Sie Ihre bestehenden Konzepte hoch — wir verknüpfen sie automatisch mit den passenden Pflichten.',
        position: 'top',
      },
      {
        target_selector: '[data-tour="mappen-editor"]',
        title: 'Mappen-Editor',
        body: 'Zusammenstellen, sortieren und als prüffertiges Paket exportieren.',
        position: 'top',
      },
    ],
  },

  alles: {
    name: 'Komplett-Tour',
    route: '/dashboard',
    steps: [
      {
        target_selector: '[data-tour="sidebar"]',
        title: 'Ihre Navigation',
        body: 'Alle Bereiche finden Sie hier — wir gehen sie kurz gemeinsam durch.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="nav-dashboard"]',
        title: 'Start',
        body: 'Ihr Startpunkt: was heute ansteht, Ihr Score, anstehende Termine.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="nav-atlas"]',
        title: 'Pflichten-Cockpit',
        body: 'Alle Pflichten strukturiert nach Themen — mit Status, Quellen und Vorlagen.',
        position: 'right',
        route: '/cockpit/atlas',
      },
      {
        target_selector: '[data-tour="nav-chat"]',
        title: 'Chat',
        body: 'Stellen Sie konkrete Fragen, lassen Sie sich Pflichten erklären oder Vorlagen vorschlagen.',
        position: 'right',
        route: '/cockpit/chat',
      },
      {
        target_selector: '[data-tour="nav-mappe"]',
        title: 'Prüfungsmappe',
        body: 'Ihr Prüf-Ordner: Nachweise sammeln, Snapshots ziehen, für den MD exportieren.',
        position: 'right',
        route: '/cockpit/mappe',
      },
      {
        target_selector: '[data-tour="nav-dokumente"]',
        title: 'Dokumente & Vorlagen',
        body: 'Geprüfte Vorlagen, eigene Uploads und Generator an einem Ort.',
        position: 'right',
        route: '/dokumente',
      },
      {
        target_selector: '[data-tour="nav-profil"]',
        title: 'Profil & Einstellungen',
        body: 'Stammdaten, Versorgungsformen, Team — die Grundlage für alle Empfehlungen.',
        position: 'right',
        route: '/onboarding/profil',
      },
      {
        target_selector: '[data-tour="admin-rd-hinweis"]',
        title: 'R&D-Bereich (Admin)',
        body: 'Als Admin sehen Sie zusätzlich den R&D-Bereich für Atlas-Pflege und Regel-Redaktion.',
        position: 'left',
      },
    ],
  },
};
