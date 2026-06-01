/**
 * Tutorial-Flows fuer das QPR-Onboarding.
 *
 * Jeder Flow ist auf einen konkreten Use-Case der Pflegekraefte zugeschnitten.
 * Die `target_selector`-Werte verweisen auf `data-tour`-Attribute, die in der
 * Integrations-Phase in den jeweiligen Pages/Components gesetzt werden.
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
    name: 'MD-Pruefung in 15 Minuten',
    route: '/onboarding/md-sprint',
    steps: [
      {
        target_selector: '[data-tour="express-tier-a"]',
        title: 'Tier-A in 15 Min',
        body: 'Bestaetige die hochpriorisierten Pflichten. Das genuegt fuer 80% der MD-Pruefung.',
        position: 'bottom',
      },
      {
        target_selector: '[data-tour="profil-wizard"]',
        title: 'Profil vervollstaendigen',
        body: 'Damit die Inferenz fuer Dich rechnet — welche Pflichten gelten?',
        position: 'right',
      },
      {
        target_selector: '[data-tour="mappe-link"]',
        title: 'Mappe oeffnen',
        body: 'Hier siehst Du deine MD-Pruefungsmappe — Drag&Drop, Snapshots vor Pruefung.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="snapshot-btn"]',
        title: 'Snapshot speichern',
        body: 'Vor MD-Termin einen Stand einfrieren.',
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
        body: 'Pflege Stammdaten, Versorgungsformen und Schwerpunkte — die Basis fuer alle Inferenz-Regeln.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="inferenz-trigger"]',
        title: 'Inferenz starten',
        body: 'Aus deinem Profil leiten wir die relevanten Pflichten ab. Trigger neu, sobald sich was aendert.',
        position: 'bottom',
      },
      {
        target_selector: '[data-tour="atlas-cockpit-tiles"]',
        title: 'Atlas-Cockpit Status',
        body: 'Die Status-Tiles zeigen dir auf einen Blick, welche Bereiche Aufmerksamkeit brauchen.',
        position: 'top',
        route: '/cockpit/atlas',
      },
      {
        target_selector: '[data-tour="mappe-link"]',
        title: 'Mappe als laufende Doku',
        body: 'Lege Nachweise direkt in die Mappe — so ist die Doku immer pruefbereit, nicht nur vor dem MD.',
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
        title: 'Frag den Atlas',
        body: 'Tippe deine Frage ein oder waehle einen Suggested-Prompt — Antworten sind immer mit Quellen belegt.',
        position: 'top',
      },
      {
        target_selector: '[data-tour="inline-pflicht-card"]',
        title: 'Pflicht im Kontext',
        body: 'Wird eine konkrete Pflicht erkannt, zeigen wir sie inline mit Status und naechsten Schritten.',
        position: 'left',
      },
      {
        target_selector: '[data-tour="cross-link-readiness"]',
        title: 'Cross-Link zu Readiness',
        body: 'Direkt aus der Antwort springst du in deine Readiness-Liste und siehst, was noch fehlt.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="pflicht-drawer"]',
        title: 'Pflicht-Detail-Drawer',
        body: 'Im Drawer findest du Vorlagen, Quellen und konkrete Umsetzungs-Hinweise zur Pflicht.',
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
        title: 'Vier Bereiche',
        body: 'Atlas-Vorlagen, eigene Uploads, Mappen-Editor und Generator — alles unter einem Dach.',
        position: 'bottom',
      },
      {
        target_selector: '[data-tour="atlas-vorlagen-download"]',
        title: 'Atlas-Vorlagen',
        body: 'Geprueft, versioniert, sofort einsatzbereit — Download als DOCX/PDF.',
        position: 'top',
      },
      {
        target_selector: '[data-tour="eigene-uploads"]',
        title: 'Eigene Uploads',
        body: 'Lade deine eigenen Konzepte hoch — wir verknuepfen sie automatisch mit passenden Pflichten.',
        position: 'top',
      },
      {
        target_selector: '[data-tour="mappen-editor"]',
        title: 'Mappen-Editor',
        body: 'Unten zusammenstellen, sortieren und als Pruef-Paket exportieren.',
        position: 'top',
      },
    ],
  },

  alles: {
    name: 'Komplett-Tour durch QPR',
    route: '/dashboard',
    steps: [
      {
        target_selector: '[data-tour="sidebar"]',
        title: 'Deine Navigation',
        body: 'Alle Top-Level-Bereiche findest du hier. Wir laufen sie kurz gemeinsam durch.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="nav-dashboard"]',
        title: 'Dashboard',
        body: 'Dein Startpunkt: offene Aufgaben, Readiness-Score, anstehende Termine.',
        position: 'right',
      },
      {
        target_selector: '[data-tour="nav-atlas"]',
        title: 'Atlas-Cockpit',
        body: 'Alle Pflichten strukturiert nach Themen — mit Status, Quellen und Vorlagen.',
        position: 'right',
        route: '/cockpit/atlas',
      },
      {
        target_selector: '[data-tour="nav-chat"]',
        title: 'Chat',
        body: 'Stelle konkrete Fragen, lass dir Pflichten erklaeren oder Vorlagen vorschlagen.',
        position: 'right',
        route: '/cockpit/chat',
      },
      {
        target_selector: '[data-tour="nav-mappe"]',
        title: 'Mappe',
        body: 'Dein Pruef-Ordner: Nachweise sammeln, Snapshots ziehen, fuer MD exportieren.',
        position: 'right',
        route: '/cockpit/mappe',
      },
      {
        target_selector: '[data-tour="nav-dokumente"]',
        title: 'Dokumente & Vorlagen',
        body: 'Atlas-Vorlagen, eigene Uploads und Generator an einem Ort.',
        position: 'right',
        route: '/dokumente',
      },
      {
        target_selector: '[data-tour="nav-profil"]',
        title: 'Profil & Einstellungen',
        body: 'Stammdaten, Versorgungsformen, Team — Grundlage fuer alle Inferenz-Regeln.',
        position: 'right',
        route: '/onboarding/profil',
      },
      {
        target_selector: '[data-tour="admin-rd-hinweis"]',
        title: 'R&D-Bereich (Admin)',
        body: 'Als Admin siehst du zusaetzlich den R&D-Bereich fuer Atlas-Pflege und Inferenz-Regeln.',
        position: 'left',
      },
    ],
  },
};
