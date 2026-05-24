# QPR-2026 — KI-nativ neu gedacht

*Divergente Produktvision: Wie sähe QPR aus, wenn man es 2027 nicht als Formular-Tool
mit KI-Beilage, sondern KI im Kern neu baute? Brille: AI-nativ, agentisch, passiv,
multimodal, prädiktiv.*

Status: **Divergente Ideensammlung** — bewusst radikal, nicht roadmap-validiert. Jede
Idee mit ihrem größten Realisierungs-Stolperstein. Bezug zur Realität: heute sind die
KI-Module laut README nur „im Datenmodell vorgesehen, ⏳ später". Diese Datei beschreibt
den Zielzustand, falls man dorthin springt.

---

## Leitprinzip: Der Dienst füttert kein Tool — das Tool versteht den Dienst

Heute ist QPR ein Self-Assessment: Der QMB beantwortet ~80–100 Checklisten-Items über
5 Qualitätsbereiche und lädt Dokumente in eine Mappe. Das ist „Mensch arbeitet für
Software". KI-nativ kehrt die Richtung um: **Die Software arbeitet kontinuierlich für
den Dienst und fragt nur, wenn sie etwas wirklich nicht ableiten kann.** Readiness ist
kein Fragebogen-Ergebnis, sondern eine laufend aktualisierte Schätzung mit Evidenz.

---

## 1. Passive Readiness — „Null-Fragen-Onboarding"

**Idee.** Statt den QMB durch 80+ Items zu führen, leitet das System den
Vorbereitungsgrad je QB-Item automatisch aus dem ab, was der Dienst ohnehin produziert:

- **Dokumenten-Inferenz statt Frage.** QMH, Hygieneplan, Fortbildungsnachweise,
  Dienst-/Tourenpläne, Pflegeverträge werden hochgeladen oder per Connector aus dem
  vorhandenen System gezogen. Ein RAG-/Klassifikator-Layer mappt jedes Dokument auf die
  konkreten Katalog-Items (`qbs[].aspects[].items[]` aus den `*_2026_2.yaml`). Ergebnis:
  „QB5 / QM-Handbuch: Nachweis erkannt (Datei X, S. 12), Stand 2025-09 → Ampel grün".
- **Ereignis- statt Selbstauskunft.** Aus dem bestehenden Ereignis-/Risikolog (Stürze,
  Beschwerden, Gewalt/Vernachlässigung, FEM) wird QB1/QB4 direkt belegt: „Sturzrisiko
  systematisch erfasst" wird nicht *gefragt*, sondern aus tatsächlich erfassten
  Risikoassessments und Folgemaßnahmen *gemessen*.
- **Pflegedoku-Anbindung.** Mit Lese-Connector zu Doku-Systemen (z. B. MediFox, Vivendi,
  DAN, Snap) wird QB2/QB3 aus realer Leistungs- und Behandlungspflegedoku abgeleitet
  statt behauptet — genau die Ergebnisqualität, die der MD ab 7/2026 sehen will.
- **Restfragen statt Fragebogen.** Übrig bleiben nur die Items, für die keine Evidenz
  existiert — typischerweise 10–15 statt 80. Diese stellt ein Konversations-Agent
  gezielt und im Klartext, mit Begründung warum.

**Mehrwert.** Onboarding-Zeit von Tagen auf Minuten; Readiness ist *belegt* statt
*behauptet*; Lückenliste zeigt nicht „nicht angekreuzt", sondern „keine Evidenz im
System".

**Größter Stolperstein: Datenzugang + DSGVO bei Patientendaten.** Pflegedoku-Connectoren
sind politisch/technisch zäh (proprietäre Systeme, kaum offene APIs, AVV nötig). Sobald
echte Versorgungsdaten klassifiziert werden, ist das Verarbeitung von
Gesundheitsdaten nach Art. 9 DSGVO + § 22 BDSG — TOM, AVV, ggf. lokale/EU-Hosting-Pflicht
für das Modell. Inferenz „Dokument X belegt Item Y" muss zudem *nachvollziehbar* sein,
sonst ist die grüne Ampel wertlos für die Haftung.

---

## 2. Multimodal — weg vom Tippen

**Idee.**
- **Papier-Doku per Foto.** Pflegekraft fotografiert eine handschriftliche
  Sturzprotokoll-/Verlaufsseite; Vision-Modell strukturiert sie (Datum, Klient,
  Ereignis, Maßnahme) und schlägt einen Ereignislog-Eintrag vor. Brücke für die vielen
  Dienste, die noch hybrid Papier/digital arbeiten.
- **Diktat statt Formular.** Ereigniserfassung per Sprache unterwegs: „Frau M., heute
  14 Uhr im Bad gestürzt, keine sichtbare Verletzung, Hausarzt informiert, Angehörige
  benachrichtigt" → strukturierter QB1/QB4-Eintrag inkl. angestoßener Meldekette.
- **Dokument im Gespräch erzeugen.** Der Konzept-/Dokumentengenerator wird vom
  Formular zum Dialog: „Erstell mir das Schutzkonzept gegen Machtmissbrauch für einen
  12-Köpfe-Betreuungsdienst Teil 1b" → Entwurf auf Basis der Fachgrundlagen + der
  org-spezifischen Daten, iterativ verfeinert.

**Mehrwert.** Erfassung am Point-of-Care, geringere Schwelle, mehr Datendichte → speist
direkt die passive Readiness aus #1.

**Größter Stolperstein: Halluzination/Fachhaftung + DSGVO-Foto.** Ein falsch
transkribiertes Sturzdatum oder eine erfundene „Hausarzt informiert"-Zeile ist ein
echter Doku-Fehler, der dem Dienst beim MD ein C/D bringt — Mensch-im-Loop-Bestätigung
ist Pflicht, kein Auto-Commit. Fotos von Papierdoku enthalten Klarnamen/Diagnosen →
Art. 9, kein Verarbeiten in nicht-vertraglich gebundenen Modellen.

---

## 3. Agentisch / proaktiv — der QM-Copilot, der nie schläft

**Idee.** Kein Dashboard, das man besuchen muss, sondern ein Agent, der den Dienst
dauerhaft beobachtet und von selbst handelt. Konkret täte er:

- **Fristen- & Gültigkeits-Wächter.** Erkennt ablaufende Fortbildungsnachweise,
  veraltete Hygiene-/QM-Stände, fehlende jährliche Belehrungen → Aufgabe + Erinnerung,
  bevor es ein Prüfbefund wird.
- **Anomalie-/Mustererkennung im Ereignislog.** „Klient K. hatte 3 Stürze in 4 Wochen,
  Maßnahmenplan unverändert" oder „Beschwerden häufen sich bei Tour 4 / einer
  Mitarbeiterin" → flaggt statistisch Auffälliges und schlägt Reaktion vor (QB1
  Destabilisierungs-Reaktion, QB4).
- **Vollständigkeits-Sentinel je Stichproben-Profil.** Da der MD ~9 Personen nach
  Mobilität/Kognition/HKP-Aufwand zieht, simuliert der Agent plausible
  Stichproben-Cluster und warnt: „Für immobile, kognitiv schwer eingeschränkte Klienten
  fehlt durchgängig die Schmerzerfassung — genau diese Gruppe wird geprüft."
- **Maßnahmen-Nachverfolgung.** Schließt den Audit-Loop: erkennt offene Maßnahmen ohne
  Wirksamkeitskontrolle und treibt sie nach.

**Mehrwert.** Verschiebt das Produkt von „Prüfungsvorbereitung 2 Wochen vorher" zu
„dauerhaft prüfungsfähig" — und damit von 80 €/Monat-Tool zu unverzichtbarer
QM-Infrastruktur.

**Größter Stolperstein: Haftung für (Nicht-)Handeln + Fehlalarm-Müdigkeit.** Wenn der
Agent eine echte Gefährdung *nicht* flaggt, stellt sich die Frage der Mit-Verantwortung
— Positionierung als Entscheidungs*unterstützung*, nie als Garant, vertraglich und im
UI klar. Umgekehrt: zu viele Warnungen → Abstumpfung. Anomalie-Statistik auf kleinen
Dienst-Datenmengen (n klein) neigt zu Scheinmustern; braucht konservative Schwellen
und Erklärbarkeit.

---

## 4. Prädiktiv — die MD-Note vor der Prüfung

**Idee.**
- **Notenprognose A/B/C/D.** Aus dem Evidenzstand je Item modelliert das System eine
  wahrscheinliche Bewertung je QB und gesamt — inkl. Unsicherheitsband. „Aktuell:
  QB3 voraussichtlich B, QB4 Risiko C."
- **Beitrags-Attribution.** „Dieser Klient / dieser Bereich wird euch ein C kosten" —
  das System benennt die 3 größten Note-Treiber und was sie konkret heben würde
  (z. B. „FEM-Dokumentation ohne richterliche Grundlage bei 2 Klienten → QB4 C-Risiko").
- **Was-wäre-wenn.** „Wenn ihr bis zur Prüfung die Schmerzerfassung für Cluster X
  nachzieht, springt die Prognose QB1 von C auf B."
- **Frühwarnung über Zeit.** Trendlinie der Readiness; Alarm bei Verschlechterung.

**Mehrwert.** Macht das abstrakte neue A/B/C/D-Schema greifbar und priorisiert die
Arbeit dort, wo sie die Veröffentlichung im Transparenzportal am stärksten verbessert.

**Größter Stolperstein: Kein Ground-Truth + Erwartungshaftung.** Das A/B/C/D-Schema ist
ab 7/2026 neu — es gibt anfangs *keine* gelabelten Prüfergebnisse zum Trainieren; die
Prognose startet zwangsläufig regelbasiert (Mapping Evidenz→Note aus den Fachgrundlagen)
und kalibriert sich erst über Jahre mit echten MD-Bescheiden (die der Dienst freiwillig
zurückspielen müsste). Und: Eine vorhergesagte „A", die zur „C" wird, ist ein
Vertrauens- und potenziell Haftungsproblem — Prognose immer als Wahrscheinlichkeit mit
Disclaimer, nie als Versprechen.

---

## 5. Fachgespräch-Simulator — KI-Prüfer mit Stimme

**Idee.** Das Fachgespräch ist ab 2026 formal gleichrangig zur Dokumentenprüfung —
genau hier scheitern Dienste, die „nur gut dokumentiert" sind. Ein Voice-Agent spielt
den MD-Prüfer:

- Stellt realistische Fachfragen je QB und Rolle (Leitung, Pflegefachperson,
  Betreuungskraft), abgestimmt auf Teil 1a vs. 1b.
- Bohrt nach wie ein echter Prüfer („Und wie genau erkennen Sie eine beginnende
  Dekubitusgefährdung? Zeigen Sie mir das am Beispiel von Herrn S.").
- Gibt strukturiertes Feedback + Score, identifiziert Wissenslücken im Team und
  speist sie zurück in den Fortbildungsplan (QB5).
- Generiert Szenarien aus den *echten* Klienten/Ereignissen des Dienstes → Training am
  realen Fall statt generisch.

**Mehrwert.** Trainiert die einzige Prüfdimension, die man nicht „nachreichen" kann —
mündliche Fachkompetenz. Starkes, emotional spürbares Differenzierungsmerkmal.

**Größter Stolperstein: Fachliche Korrektheit + Stimme/DSGVO.** Ein Simulator, der
falsche Fachstandards „belohnt", trainiert das Team in die Irre — der Fragen-/
Bewertungskern muss gegen die Fachgrundlagen verankert und fachlich reviewt sein, nicht
frei halluziniert. Voice bedeutet biometrienahe Sprachdaten + ggf. Klientennamen im
Szenario → Einwilligung, Löschkonzept, EU-Verarbeitung.

---

## Querschnitt-Stolpersteine (gelten für alles oben)

- **Art. 9 DSGVO / Gesundheitsdaten.** Sobald echte Versorgungsdaten ins Modell gehen:
  AVV mit Modell-Anbieter, EU-/lokales Hosting bevorzugt, Datenminimierung,
  Zweckbindung, Löschkonzept. Das ist die härteste Eintrittsbarriere — und zugleich der
  Burggraben, wenn man es sauber löst.
- **Halluzination im regulierten Kontext.** Jede generierte Doku/Aussage kann
  prüfungsrelevant sein. Grundregel: KI *schlägt vor*, Mensch *verantwortet*; alles
  Auto-Erzeugte ist als Entwurf markiert und bestätigungspflichtig.
- **Erklärbarkeit als Pflicht, nicht Kür.** „Grün, weil Dokument X S.12" und „C-Risiko,
  weil Y" — ohne nachvollziehbare Evidenzkette ist weder Readiness noch Prognose im
  Haftungskontext brauchbar.
- **EU AI Act.** Note-Prognose / Risiko-Scoring im Pflegekontext kann je nach
  Ausgestaltung erhöhte Transparenz-/Dokumentationspflichten auslösen — früh
  mitdenken.
- **Datendünne pro Tenant.** Ein einzelner Dienst liefert wenig Daten; viele Muster
  (Anomalie, Prognose) werden erst über die Tenant-Flotte robust — was wiederum
  Cross-Tenant-Lernen sauber anonymisiert voraussetzt (org_id-Scoping nicht aufweichen).

---

## Sequenz, falls man es bauen würde

1. **Multimodale Erfassung (#2)** + **Dokumenten-Inferenz (#1, Teil 1)** — füllt das
   System überhaupt erst mit ableitbarer Evidenz, ohne fremde Connectoren.
2. **Agentischer Fristen-/Anomalie-Wächter (#3)** auf den vorhandenen Ereignis-/
   Doku-Daten — sofort spürbarer Nutzen, geringes Halluzinationsrisiko.
3. **Regelbasierte Note-Prognose (#4)** aus Evidenzstand — ohne ML-Ground-Truth.
4. **Fachgespräch-Simulator (#5)** als High-Margin-Add-on.
5. **Pflegedoku-Connectoren (#1, Teil 3)** zuletzt — höchster DSGVO-/Integrationsaufwand,
   aber dann der echte Burggraben.
