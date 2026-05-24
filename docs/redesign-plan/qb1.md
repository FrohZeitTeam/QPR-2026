# QB1 — Allgemeine und risikobezogene Aspekte (Teil 1a + Teil 1b)

> Planungs-Agent: QM-Fachplaner QB1. Quelle des Ausgabeformats und der verbindlichen
> Design-Regeln: `docs/redesign-plan/00-uebersicht.md`. Vision: `docs/qpr-readiness-redesign-konzept.md`.
> NUR Plan, kein Code, keine Migration.

---

## 0. Wichtigster fachlicher Befund vorab (Experten-Check) — bitte zuerst lesen

Die Recherche an den **amtlichen QPR-2026-Richtlinien** (MD Bund, gültig ab 01.07.2026,
PDF-Fassungen Teil 1a vom 19.05.2025 und Teil 1b vom 05.12.2025) ergibt eine **strukturelle
Abweichung** zwischen unserem Seed-Katalog und dem echten Prüfinstrument, die das gesamte
QB1-Redesign prägt:

**Der amtliche Prüfbogen A (personenbezogene Versorgung) hat in QB1 genau DREI Qualitätsaspekte
— in 1a und 1b identisch aufgebaut:**

| amtl. QA | Titel | Qualitätsaussage (sinngemäß) |
|---|---|---|
| **1.1** | Aufnahmemanagement | wesentliche Infos zu Beginn/Übernahme erhoben & genutzt (nur wenn Aufnahme/KH-Aufenthalt in den letzten 6 Monaten) |
| **1.2** | Erfassung von und Reaktion auf **Risiken und Gefahren** | trägt im Rahmen seiner Möglichkeiten zur Vermeidung unerwünschter Ereignisse bei |
| **1.3** | Erfassung von und Reaktion auf Anzeichen einer **Destabilisierung der Versorgungssituation** | erfasst Hinweise & leitet im Rahmen der Einwirkungsmöglichkeiten Maßnahmen ein |

**Das zentrale Prüfprinzip von QA 1.2/1.3 lautet wörtlich: „offenkundige Risiken und Gefahren …
d. h. Sachverhalte, die die Mitarbeiterinnen und Mitarbeiter im Rahmen der Durchführung des
individuellen … Auftrags wahrnehmen, *ohne hierfür gesonderte Assessmentschritte zu unternehmen*"**
(QPR 1a S. 53; 1b S. 38).

**Konsequenz — unser Seed-Katalog ist in QB1 fachlich zu „klinisch" geschnitten:**
- Unsere Items **QB1.2.1–QB1.2.4** verlangen *validierte Skalen* (STRATIFY/Morse, Braden/Norton,
  MNA/MUST, NRS/BESD). Das ist die Systematik des **stationären** MD-Instruments bzw. gehört in 1a
  thematisch zur **Leistungserbringung (QB2/QB3)** — **nicht** in QB1. Der amtliche QB1 prüft
  explizit *kein* formales Assessment, sondern **Wahrnehmen → Berücksichtigen in der Planung →
  Aufzeigen → (1a:) Beraten**.
- Für **1b (Betreuungsdienst)** ist das doppelt wichtig: Betreuungskräfte (§ 53b SGB XI) dürfen
  und sollen **keine** klinischen Skalen anwenden. QB1.2 in 1b ist rein **beobachtungs- und
  kommunikationsbasiert** (erkennen → in Betreuungsplanung berücksichtigen → aufzeigen), und der
  amtliche 1b-Katalog nennt als gesundheitsbedingtes Beispielrisiko nur „z. B. Sturzgefahr"
  (Dekubitus/Ernährungsskalen fehlen dort bewusst).

**Empfehlung an die Synthese/Architektur (nicht Teil dieses Plans, aber blockierend):**
Den Seed-Katalog QB1 an die amtliche 3-QA-Struktur angleichen. Damit das Redesign **trotzdem
sofort nutzbar** ist und keine Vorarbeit verworfen wird, mappe ich unten **beide Welten**: ich
gebe für **jedes vorhandene Seed-Item** eine objektive Frage — gruppiere sie aber sichtbar unter
den amtlichen QA 1.1 / 1.2 / 1.3 und markiere, wenn ein Seed-Item fachlich **nach QB2/QB3/QB5
gehört** (= „Relevanz-Hinweis: nicht QB1-prüfungswirksam"). So bleibt jede Frage lösbar, aber die
abgeleitete **Bereitschaft** wird an der echten MD-Logik berechnet.

### A/B/C/D-Logik für QB1 (amtlich, je QA) — wird zum `signal` gemappt

| amtl. | Bedeutung (QB1, je versorgte Person) | unser `signal` |
|---|---|---|
| **A** | keine Auffälligkeit — *auch* wenn der Dienst beraten hat, die Person aber keine Konsequenz zog | `stark` |
| **B** | Auffälligkeit ohne erwartbare Risiken/Folgen (z. B. Doku unvollständig, aber Beratung/angemessene Reaktion erfolgte) | `teil` |
| **C** | Defizit mit Risiko: offenkundige Risiken **nicht erkannt** / nicht berücksichtigt | `offen` |
| **D** | Defizit mit eingetretenen Folgen (z. B. vermeidbarer Sturz) | `offen` + Sofort-Hinweis |

Wichtig fürs Scoring (HEART-relevant): **A trotz „Person zieht keine Konsequenz"** und
**B trotz lückenhafter Doku, wenn fachlich reagiert wurde** — d. h. **Fachhandeln schlägt
Doku-Vollständigkeit**. Das ist der amtliche „Fachgespräch ≥ Aktenlage"-Gedanke (QPR-Neuerung
2026) und muss in den Optionen abbildbar sein (Option „mündlich reagiert, nicht dokumentiert"
darf **nicht** automatisch `offen` werden, sondern `teil`).

### Prüfmethoden & Stichprobe (steuert Vernetzung, je Prüfteil)
- **Drei gleichgewichtige Methoden:** Aktenlage (Doku) · **Fachgespräch** · Inaugenscheinnahme
  (mit Einwilligung). QB1 wird ganz wesentlich aus **Beobachtung + Fachgespräch** bewertet, nicht
  nur aus Papier → unsere Optionen müssen „so machen wir es" abfragen, nicht „liegt Formular X vor".
- **Stichprobe 1a:** Zufallsauswahl **9 Personen**, differenziert nach **Mobilität & kognitiven
  Fähigkeiten** (Module 1+2 des Begutachtungsinstruments → Teilgruppen A/B/C) + Markern für
  aufwändige HKP / AKI / pHKP. → Diese Merkmale liegen im **Stammdaten-/Klientenprofil** und
  speisen die Relevanz (s. Vernetzung).
- **Stichprobe 1b:** Zufallsauswahl **6 Personen** (5× Pflegegrad 2/3, 1× PG 4/5), **keine**
  Mobilitäts-/Kognitions-Matrix, keine HKP-Marker. Personen < PG 2 sowie reine § 45a/45b-Fälle
  zählen **nicht**.
- **1.1 nur prüfungsrelevant**, wenn Aufnahme **oder** Krankenhausaufenthalt in den **letzten
  6 Monaten** (geplante KH-Aufenthalte ≤ 2 Tage ohne OP ausgenommen). → starke Frage↔Frage-Inferenz
  (s. u.).

Quellen: MD Bund, QPR ambulante Pflege **Teil 1a** (Fassung 19.05.2025), Anlage 1 Prüfbogen A,
Ziff. 8 (Stichprobe S. 25–27) und QB1 S. 48–57. MD Bund, QPR **Teil 1b** (Fassung 05.12.2025),
QB1 S. 34–43, Stichprobe S. 21–23. Übergreifend: G-BA-/MD-Bewertungssystematik A–D; AOK-GP &
medizinischerdienst.de (Inkrafttreten 01.07.2026, Personenzentrierung, Fachgespräch gleichrangig).
Querverweis: `docs/qpr-fachgrundlagen.md` §§ 2–5.

---

## Lesehilfe zum Format
Jede Einheit folgt 00-uebersicht.md. `signal ∈ {stark, teil, offen, n.z.}`;
`aktion ∈ {dokument:<id>, prozess:<hinweis>, nachweis:<was>}`. Template-IDs sind gegen
`document_generator.py` REGISTRY + `item_template_map.py` geprüft; **fett** = existiert,
*kursiv mit „LÜCKE"* = fehlt noch.

---

# TEIL 1a — Ambulante Pflegedienste (QB1)

> Amtlicher Rahmen: QB1 = QA 1.1 Aufnahmemanagement · QA 1.2 Risiken/Gefahren · QA 1.3
> Destabilisierung. Unsere 17 Seed-Items werden darunter gruppiert.

## QA 1.1 — Aufnahmemanagement (Seed-Aspekt QB1.1)

### QB1.1.1 — Strukturierte Aufnahme (versorgungsrelevante Infos)
- Amtlich heute (Seed): „Werden bei der Aufnahme alle versorgungsrelevanten Informationen strukturiert erfasst?" (impliziter ABCD)
- Amtl. QPR-Leitfrage 1.1.1: „Ist ein strukturiertes Vorgehen … erkennbar? Wurden individuelle pflegerelevante Einschränkungen, Ressourcen und Fähigkeiten erfasst?"
- NEU – objektive Frage(n):
  1. „Wie sammeln Sie bei einer neuen versorgten Person die pflegerelevanten Informationen?"
  2. (Folge) „Erfassen Sie dabei auch **Ressourcen/Fähigkeiten** — nicht nur Defizite?" [ja, im Formular vorgesehen · teils · nein]
- Optionen (fragenspezifisch):
   • Mit einem festen Aufnahme-/Anamnesebogen (Strukturmodell SIS o. ä.) → signal: stark · aktion: nachweis:Aufnahme-/Anamnesebogen (ausgefülltes Muster)
   • Mit eigenem Formular, aber ohne festen Aufbau → signal: teil · aktion: dokument:**aufnahmebogen** + dokument:**pflegeanamnese**
   • Informationen werden frei im Verlauf notiert → signal: offen · aktion: dokument:**aufnahmebogen** + prozess:Aufnahme-Routine als Standard festlegen
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:**aufnahmebogen** + dokument:**pflegeanamnese** + prozess:Kurzanleitung Erstaufnahme
- Vernetzung: auto-befüllbar aus **Stammdaten** (Software/Doku-System → Strukturmodell-Hinweis) und aus erzeugtem `aufnahmebogen`/`pflegeanamnese` (Dokument erzeugt → Item „belegt"). Beantwortet QB1.1.3 (Wünsche) und QB1.4.1 (Erstgespräch) teilweise vor; Relevanz nur scharf, wenn Aufnahme/KH-Aufenthalt < 6 Monate (sonst QA 1.1 „entfällt"). Leistungs-Relevanz: immer (leistungsunabhängig).
- Fachlicher Check: QPR 1a S. 49–51. Amtlich wird **ein strukturiertes Vorgehen** geprüft, ausdrücklich **kein** bestimmtes Formular vorgeschrieben (Strukturmodell „kann", nicht „muss"). Caveat: Option „frei notiert" darf nicht hart abgewertet werden, wenn im Fachgespräch belegt ist, dass Infos genutzt werden (→ B statt C). Offene Frage fürs Experten-Review: SIS-spezifische Felder als optionale Häkchen anbieten?
- Fehlende Vorlage? Nein — `aufnahmebogen`, `pflegeanamnese`, `stammblatt` vorhanden.

### QB1.1.2 — Vorbefunde / Arztberichte / Entlassdokumente berücksichtigt
- Amtlich heute (Seed): „Werden vorhandene Vorbefunde, Arztberichte und Entlassdokumente bei der Aufnahme berücksichtigt?"
- Amtl. QPR-Leitfrage 1.1.3 (nur 1a): „Wurden weitergehende Infos mit Relevanz für die Pflege erhoben (z. B. Medikation, Behandlungsverläufe, Versorgung durch andere)?"
- NEU – objektive Frage(n): „Woher beziehen Sie bei Aufnahme/Übernahme die medizinischen Vorinformationen (Diagnosen, Medikation, KH-Entlassbrief)?"
- Optionen:
   • Wir holen aktiv Arztbrief/Medikationsplan/Überleitbogen ein und legen ihn ab → signal: stark · aktion: nachweis:Überleitbogen/Entlassbrief in Akte
   • Wir übernehmen, was Angehörige/Person mitbringen → signal: teil · aktion: dokument:**arzt_kommunikationsblatt** + prozess:Checkliste „benötigte Vorbefunde"
   • Wir erfragen mündlich, dokumentieren aber selten → signal: offen · aktion: dokument:**arzt_kommunikationsblatt** + prozess:Routine zur Vorbefund-Anforderung
   • Trifft selten zu (kaum Übernahmen/KH-Fälle) → signal: n.z. (wenn keine Aufnahme/KH < 6 Mon.)
- Vernetzung: auto-befüllbar aus **Ereignislog** (erfasster KH-Aufenthalt → triggert diese Frage) und Stammdaten (kooperierende Hausärzte). Frage↔Frage: „n.z."-Logik gekoppelt an QA-1.1-Relevanzfenster (< 6 Monate). Leistungs-Relevanz: höher bei HKP/Behandlungspflege (QB3 vorhanden).
- Fachlicher Check: QPR 1a S. 50 nennt Medikation/Behandlungsverläufe/andere Anbieter ausdrücklich → in 1b **nicht** als eigene Leitfrage enthalten (1a-Spezifikum!). Caveat: kein „Bringschuld der Person"-Framing; amtlich zählt, ob der Dienst die Infos *erhoben* hat.
- Fehlende Vorlage? Nein — `arzt_kommunikationsblatt` (QB3) passt; alternativ `hkp_kommunikationslog`.

### QB1.1.3 — Wünsche, Gewohnheiten, Präferenzen dokumentiert
- Amtlich heute (Seed): „Sind die Wünsche, Gewohnheiten und Präferenzen der versorgten Person dokumentiert?"
- Amtl. QPR-Leitfrage 1.1.2: „Wurde(n) die versorgte Person bzw. ihre An- und Zugehörigen zu ihrer Sichtweise … befragt?"
- NEU – objektive Frage(n): „Wie halten Sie die persönlichen Wünsche, Gewohnheiten und Vorlieben der versorgten Person fest?"
- Optionen:
   • Eigener Biographie-/Präferenzteil im Anamnesebogen, regelmäßig ergänzt → signal: stark · aktion: nachweis:Biographie-/Präferenzbogen
   • Erfasst bei Aufnahme, danach selten aktualisiert → signal: teil · aktion: dokument:**pflegeanamnese** + prozess:Präferenzen bei Planungs-Updates mitführen
   • Nur einzelne Notizen im Verlauf → signal: offen · aktion: dokument:**pflegeanamnese**
   • Noch nicht systematisch → signal: offen · aktion: dokument:**pflegeanamnese** + dokument:**stammblatt**
- Vernetzung: auto-befüllbar aus erzeugter `pflegeanamnese` (Biographieteil) → belegt zugleich QB1.4.3 (Partizipation) und QB2-Personenzentrierung. Frage↔Frage: starke Antwort hier hebt QB1.4.3 auf mind. `teil`. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1a S. 50 — Kern ist **Partizipation** (Person konnte Wünsche äußern, Perspektive floss in Planung ein), nicht bloße Formularvollständigkeit. Passt zur Personenzentrierungs-Neuerung 2026 (Fachgrundlagen §5).
- Fehlende Vorlage? Nein.

### QB1.1.4 — Schweigepflichtentbindung / Einwilligung
- Amtlich heute (Seed): „Liegt eine aktuelle Schweigepflichtentbindung bzw. Einwilligung zur Informationsweitergabe vor?"
- NEU – objektive Frage(n): „Wie regeln Sie die Einwilligung zur Datenweitergabe (Schweigepflichtentbindung) mit der versorgten Person?"
- Optionen:
   • Unterschriebene Einwilligung liegt für jede Person vor → signal: stark · aktion: nachweis:unterschriebene Einwilligungserklärung
   • Vordruck vorhanden, aber nicht lückenlos eingeholt → signal: teil · aktion: dokument:**einwilligungsdokument** + prozess:Einwilligung fest in Aufnahme aufnehmen
   • Mündlich geregelt, nicht schriftlich → signal: offen · aktion: dokument:**einwilligungsdokument**
   • Noch kein Vordruck → signal: offen · aktion: dokument:**einwilligungsdokument** + prozess:Kurzanleitung Datenschutz bei Aufnahme
- Vernetzung: auto-befüllbar aus erzeugtem `einwilligungsdokument`; **datenschutzrechtlich gekoppelt an QB5.6.4 (Datenschutz)** → eine Antwort hier speist QB5.6.4 vor. Leistungs-Relevanz: immer.
- Fachlicher Check: **Relevanz-Hinweis** — im amtlichen **Prüfbogen A QB1** ist die Schweigepflichtentbindung **kein eigener Qualitätsaspekt**; Datenschutz/Einwilligung ist organisatorisch (Prüfbogen B / QB5-Nähe) bzw. Querschnitt. Für die *Bereitschaft* dennoch sinnvoll (rechtliche Grundvoraussetzung der Informationsweitergabe in 1.1/1.3). Empfehlung: als QB1-Frage behalten, aber Signal **nicht** in den amtlichen QA-1.1-Score von QB1 einrechnen, sondern QB5.6.4 zuordnen. Hinweis: `einwilligungsdokument` ist im Code als „ENTWURF — juristisch zu prüfen" markiert → Disclaimer beibehalten.
- Fehlende Vorlage? Nein (`einwilligungsdokument` vorhanden). Hinweis: in `item_template_map._MAP_1A` ist QB1.1.4 **nicht** hinterlegt → ergänzen mit `["einwilligungsdokument"]`.

## QA 1.2 — Erfassung von und Reaktion auf Risiken und Gefahren (Seed-Aspekt QB1.2)

> **Leit-Item dieses QB** und Referenz-Beispiel im Redesign-Konzept (§3). Amtliche Leitfragen 1a:
> (1) offenkundige Risiken erkannt? (2) in Maßnahmenplanung berücksichtigt? (3) Person/Angehörigen
> aufgezeigt? (4) dazu beraten? — **kein formales Assessment verlangt.**

### QB1.2.1 — Sturzrisiko (→ amtlich: Teil der „offenkundigen Risiken")
- Amtlich heute (Seed): „Wird das Sturzrisiko bei allen versorgten Personen systematisch erfasst und bewertet?" (verlangt STRATIFY/Morse)
- NEU – objektive Frage(n): „Wie gehen Sie mit einem erkennbaren **Sturzrisiko** um (z. B. unsicherer Gang, Stolperfallen in der Wohnung)?"
- Optionen:
   • Wir erkennen es, halten es fest und passen Maßnahmen/Beratung an → signal: stark · aktion: nachweis:Eintrag in Planung + Beratungsvermerk
   • Wir erkennen & besprechen es mündlich, dokumentieren aber knapp → signal: teil · aktion: dokument:**beratungsprotokoll_risiken** (Hinweis dokumentieren)
   • Wir nutzen einen Risiko-Sammelbogen → signal: stark · aktion: nachweis:**risikoassessment_bogen** (ausgefüllt)
   • Wir haben dafür noch kein festes Vorgehen → signal: offen · aktion: dokument:**risikoassessment_bogen** + dokument:**beratungsprotokoll_risiken** + prozess:Verfahrensregel „offenkundige Risiken"
- Vernetzung: auto-befüllbar aus **Ereignislog** (`sturzprotokoll`-Einträge = lebender Beleg „Sie beherrschen Sturzrisiken"), aus erzeugtem `risikoassessment_bogen`, und aus **Klientenprofil** (Mobilität beeinträchtigt → Frage besonders relevant, korrespondiert zu Stichprobenmerkmal Modul 1). Frage↔Frage: gemeinsame **Risiko-Routine-Frage** (s. QB1.2.5) deckt 1.2.1–1.2.4 ab. Leistungs-Relevanz: immer (offenkundig, leistungsunabhängig).
- Fachlicher Check: **Korrektur ggü. Seed.** QPR 1a S. 52–54: geprüft wird **offenkundig**, ausdrücklich **ohne gesonderte Assessmentschritte**. Validierte Skalen (Morse/STRATIFY) sind im *stationären* Instrument verankert bzw. fallen in 1a unter die Leistungserbringung — **nicht** Voraussetzung in QB1. Das Skalen-Framing des Seed ist zu streng und würde Nutzer fälschlich „rot" zeigen. C trifft nur zu, wenn ein **offenkundiges** Risiko **nicht erkannt** wurde; D bei eingetretenem vermeidbarem Sturz. Skala bleibt als *optionaler* Stärke-Beleg (`risikoassessment_bogen`), nicht als Pflicht.
- Fehlende Vorlage? Nein — `risikoassessment_bogen`, `beratungsprotokoll_risiken`, `sturzprotokoll` decken ab.

### QB1.2.2 — Dekubitusrisiko (→ offenkundig: auffälliger Hautzustand)
- Amtlich heute (Seed): „Wird das Dekubitusrisiko … systematisch erfasst und bewertet?" (verlangt Braden/Norton)
- NEU – objektive Frage(n): „Wie reagieren Sie, wenn Ihnen ein erhöhtes **Dekubitusrisiko** auffällt (z. B. Hautrötung, Immobilität, Bettlägerigkeit)?"
- Optionen:
   • Erkennen, dokumentieren, Maßnahmen/Beratung anpassen, ggf. Arzt einbeziehen → signal: stark · aktion: nachweis:Hautbefund-/Verlaufseintrag + Arztinfo
   • Erkennen & mündlich an Pflegefachkraft/Arzt weitergeben → signal: teil · aktion: dokument:**hautbefund_verlaufsbogen** + dokument:**beratungsprotokoll_risiken**
   • Nutzen Hautbeobachtungs-/Risikobogen → signal: stark · aktion: nachweis:**hautbefund_verlaufsbogen**
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:**risikoassessment_bogen** + prozess:Verfahrensregel Hautbeobachtung
- Vernetzung: auto-befüllbar aus `hautbefund_verlaufsbogen` (Bestand) und Klientenprofil (immobil). Frage↔Frage: gekoppelt an QB2.2.3 (Hautinspektion, 1a) und QB3.2 (Dekubitusprophylaxe, wenn HKP). Leistungs-Relevanz: stärker bei immobilen Personen / Behandlungspflege.
- Fachlicher Check: QPR 1a S. 53 nennt „auffälliger Hautzustand" und „Gefahr der Entstehung eines Dekubitus" ausdrücklich als gesundheitsbedingtes offenkundiges Risiko. Braden/Norton = nicht verlangt in QB1; gehört (wenn überhaupt) zur HKP-Wundprophylaxe (QB3). **Relevanz-Hinweis:** die eigentliche Prophylaxe-*Durchführung* ist QB3.2.3, nicht QB1.
- Fehlende Vorlage? Nein (`hautbefund_verlaufsbogen` in `item_template_map` für QB2.5.3 referenziert — auch hier nutzbar).

### QB1.2.3 — Mangelernährung / Dehydration
- Amtlich heute (Seed): „Wird das Risiko einer Mangelernährung oder Dehydration systematisch erfasst?" (verlangt MNA/MUST)
- NEU – objektive Frage(n): „Wie gehen Sie mit Anzeichen für **Mangelernährung oder zu wenig Trinken** um (z. B. Gewichtsverlust, kaum Essen/Trinken im Haushalt)?"
- Optionen:
   • Erkennen, festhalten, Person/Angehörige beraten, ggf. Arzt/Pflegedienst informieren → signal: stark · aktion: nachweis:Beratungs-/Kommunikationsvermerk
   • Erkennen & mündlich weitergeben, knappe Doku → signal: teil · aktion: dokument:**beratungsprotokoll_risiken**
   • Erfassen Gewicht/Trinkmenge strukturiert → signal: stark · aktion: nachweis:Gewichts-/Trinkverlauf
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:**beratungsprotokoll_risiken** + prozess:Routine „Ernährung/Flüssigkeit beobachten"
- Vernetzung: auto-befüllbar aus `beratungsprotokoll_risiken`; Frage↔Frage gekoppelt an QB2.3 (Ernährung, 1a Leistung). Leistungs-Relevanz: höher, wenn Ernährungs-/Trinkleistungen vereinbart.
- Fachlicher Check: QPR 1a S. 53 nennt „Ernährungsprobleme" als offenkundiges Beispiel. MNA/MUST = Screening-Instrumente der Leistungsebene, nicht QB1-Pflicht. Amtlicher A-Fall: Dienst hat beraten, Person zieht keine Konsequenz → trotzdem A.
- Fehlende Vorlage? Nein. (Optionaler künftiger Mehrwert: schlankes „Ernährungs-/Trink-Beobachtungsblatt" — derzeit über `beratungsprotokoll_risiken` + freie Verlaufsdoku abbildbar; **keine** dringende Lücke.)

### QB1.2.4 — Schmerz
- Amtlich heute (Seed): „Wird das Schmerzrisiko bzw. das Vorliegen von Schmerzen systematisch erhoben?" (verlangt NRS/VRS/BESD)
- NEU – objektive Frage(n): „Wie gehen Sie damit um, wenn eine versorgte Person **Schmerzen** zu haben scheint?"
- Optionen:
   • Erkennen, festhalten, an Arzt/Pflegefachkraft weitergeben → signal: stark · aktion: nachweis:Schmerz-/Kommunikationsvermerk
   • Erkennen & mündlich melden, knappe Doku → signal: teil · aktion: dokument:**beratungsprotokoll_risiken**
   • Strukturierte Schmerzeinschätzung vorhanden → signal: stark · aktion: nachweis:**schmerzprotokoll**
   • Noch kein festes Vorgehen → signal: offen · aktion: prozess:Schmerzbeobachtung an Pflegefachkraft koppeln
- Vernetzung: Frage↔Frage gekoppelt an QB3.3 (Schmerzmanagement, nur 1a/HKP). Leistungs-Relevanz: Behandlungspflege.
- Fachlicher Check: **Relevanz-Hinweis** — Schmerz ist im amtlichen QB1 1a **kein** eigenständiger offenkundiger Risikopunkt (anders als Sturz/Dekubitus/Ernährung, die S. 53 explizit nennt). Systematisches Schmerzassessment ist **QB3.3** (HKP). Empfehlung: als „offenkundiges Risiko" weich behalten, Score primär QB3.3 zuordnen. Bei **1b ganz streichen** (keine Behandlungspflege).
- Fehlende Vorlage? Nein (`schmerzprotokoll` QB3 vorhanden).

### QB1.2.5 — Risiken in Pflegeplanung berücksichtigt (amtl. Leitfrage 1.2.2)
- Amtlich heute (Seed): „Werden alle erfassten Risiken in der Pflegeplanung konkret berücksichtigt?"
- NEU – objektive Frage(n) (**zentrale Routine-Frage**, beantwortet 1.2.1–1.2.4 mit): „Wenn Sie ein Risiko bemerken — was passiert dann konkret?" (Mehrfachauswahl)
- Optionen:
   • Es fließt als Maßnahme in die Pflegeplanung ein → signal: stark · aktion: nachweis:Maßnahmeneintrag in **pflegeplanung**
   • Person/Angehörige werden aufgeklärt und beraten → signal: stark · aktion: nachweis:**beratungsprotokoll_risiken**
   • Es wird im Team mündlich besprochen, aber nicht in der Planung verankert → signal: teil · aktion: dokument:**pflegeplanung** + prozess:Risiken→Maßnahme-Verknüpfung als Standard
   • Es bleibt meist unverbunden / kein fester Ablauf → signal: offen · aktion: dokument:**pflegeplanung** + dokument:**beratungsprotokoll_risiken** + prozess:Verfahrensregel „Risiko→Maßnahme→Beratung"
- Vernetzung: **Schlüssel-Inferenz** — beantwortet QB1.2.1–1.2.4 (Reaktions-Teil) und QB1.4.2 (Maßnahmen aus Planung) gemeinsam vor; auto-belegt durch erzeugte `pflegeplanung` + `beratungsprotokoll_risiken`. Leistungs-Relevanz: immer.
- Fachlicher Check: Bündelt amtliche Leitfragen 1.2.2 (Berücksichtigung in Planung), 1.2.3 (Aufzeigen) und 1.2.4 (Beraten) — die der MD je versorgte Person bewertet (QPR 1a S. 52). Diese Frage ist der eigentliche **Score-Träger** von QA 1.2.
- Fehlende Vorlage? Nein.

## QA 1.3 — Reaktion auf Risiken & Destabilisierung (Seed-Aspekt QB1.3)

> Amtlich umfasst QA 1.3 die **Destabilisierung der Versorgungssituation** (Überforderung des
> Hilfenetzes / abnehmende Selbstpflegefähigkeit). Die Seed-Items QB1.3.x mischen „akute
> Verschlechterung", „Information Angehörige/Arzt" und „Sturzanalyse" — teils QA 1.3, teils QB5
> (Notfall-VA) / Ereignisauswertung. Unten zugeordnet.

### QB1.3.1 — Verfahren bei akuter Verschlechterung (Notfall/Eskalation)
- Amtlich heute (Seed): „Gibt es festgelegte Verfahren für den Umgang mit akuten Verschlechterungen des Gesundheitszustands?"
- NEU – objektive Frage(n): „Was tun Ihre Mitarbeitenden, wenn sich der Zustand einer versorgten Person plötzlich verschlechtert?"
- Optionen:
   • Schriftlicher Notfall-/Eskalationsplan, allen bekannt → signal: stark · aktion: nachweis:**notfallplan** (+ Aushang-Variante)
   • Mündlich eingespielte Abläufe, nicht verschriftlicht → signal: teil · aktion: dokument:**notfallplan** + prozess:Eskalationswege verschriftlichen
   • Von Person zu Person unterschiedlich → signal: offen · aktion: dokument:**notfallplan**
   • Noch kein festgelegtes Verfahren → signal: offen · aktion: dokument:**notfallplan** + prozess:Kurzanleitung Notfallkette
- Vernetzung: auto-belegt durch erzeugten `notfallplan`; **Relevanz-Hinweis:** dies ist fachlich eher **QB5 (organisatorische VA)** als personenbezogenes QA 1.3 — Signal QB5 zuordnen, in QB1 als Kontext anzeigen. Frage↔Frage: speist QB5-Notfallmanagement. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1a QB1 1.3 zielt auf **schleichende Destabilisierung**, nicht auf den medizinischen Akut-Notfall; der gehört zur einrichtungsbezogenen Organisation. Caveat fürs Review: Doppelnutzung der Frage für QB1-Kontext + QB5-Score.
- Fehlende Vorlage? Nein (`notfallplan` vorhanden, inkl. Aushang/Karte-Varianten).

### QB1.3.2 — Zeitnahe Maßnahmen bei Zustandsveränderung dokumentiert
- Amtlich heute (Seed): „Werden bei Veränderungen des Gesundheitszustands zeitnah Maßnahmen eingeleitet und dokumentiert?"
- NEU – objektive Frage(n): „Wie halten Sie fest, wenn sich bei einer versorgten Person etwas verändert und Sie reagieren?"
- Optionen:
   • Strukturierte Verlaufs-/Berichtsdoku mit Datum & Maßnahme → signal: stark · aktion: nachweis:Verlaufseintrag
   • Wir reagieren zuverlässig, dokumentieren aber knapp → signal: teil · aktion: dokument:**beratungsprotokoll_risiken** + prozess:Verlaufseintrag bei jeder Reaktion
   • Reaktion v. a. mündlich/telefonisch → signal: teil · aktion: dokument:**arzt_kommunikationsblatt**
   • Kein fester Ablauf → signal: offen · aktion: prozess:Verlaufsdoku-Standard + dokument:**beratungsprotokoll_risiken**
- Vernetzung: gekoppelt an QB1.2.5 (Reaktions-Routine) und QB1.3.3 (Information). Auto-befüllbar aus Ereignislog. Leistungs-Relevanz: immer.
- Fachlicher Check: Amtlich relevant ist, **dass reagiert wurde** (Fachhandeln), die Doku-Lücke allein = B, nicht C (QPR 1a S. 54 B-Hinweis). Option „knappe Doku" daher `teil`, nicht `offen`.
- Fehlende Vorlage? Nein.

### QB1.3.3 — Angehörige / Hausärzte informiert
- Amtlich heute (Seed): „Werden Angehörige und ggf. Hausärzte bei relevanten Veränderungen informiert?"
- NEU – objektive Frage(n): „Wie informieren Sie Angehörige bzw. Hausarzt, wenn etwas Wichtiges passiert?"
- Optionen:
   • Fester Kommunikationsweg, dokumentiert (wer/wann/was) → signal: stark · aktion: nachweis:**angehoerigen_kommunikationsprotokoll** / **arzt_kommunikationsblatt**
   • Wir informieren zuverlässig, dokumentieren aber selten → signal: teil · aktion: dokument:**angehoerigen_kommunikationsprotokoll**
   • Nur in Ausnahmefällen → signal: offen · aktion: dokument:**arzt_kommunikationsblatt** + prozess:Informationspflichten festlegen
   • Kein fester Ablauf → signal: offen · aktion: dokument:**angehoerigen_kommunikationsprotokoll** + dokument:**arzt_kommunikationsblatt**
- Vernetzung: auto-belegt durch erzeugte Kommunikationsprotokolle; Frage↔Frage: speist QB1.3 (Aufzeigen/Beraten-Anteil) und QB4.1 (Angehörigenarbeit). Leistungs-Relevanz: immer; Arzt-Anteil stärker bei HKP.
- Fachlicher Check: amtlich Teil von „Aufzeigen/Beraten" (1.2 LF3/4 bzw. 1.3 LF2). Korrekt als Reaktions-/Kommunikationsnachweis.
- Fehlende Vorlage? Nein.

### QB1.3.4 — Sturz-/Zwischenfallereignisse dokumentiert & analysiert
- Amtlich heute (Seed): „Werden Sturz- oder andere Zwischenfallsereignisse dokumentiert und analysiert?"
- NEU – objektive Frage(n): „Wie gehen Sie mit einem Sturz oder Zwischenfall im Nachgang um?"
- Optionen:
   • Sturz-/Ereignisprotokoll + Auswertung/Konsequenz → signal: stark · aktion: nachweis:**sturzprotokoll** + Auswertungsvermerk
   • Wir protokollieren, werten aber nicht systematisch aus → signal: teil · aktion: dokument:**sturzprotokoll** + prozess:Ereignisse periodisch auswerten (CIRS-nah)
   • Nur formlose Notiz → signal: offen · aktion: dokument:**sturzprotokoll**
   • Kein festes Vorgehen → signal: offen · aktion: dokument:**sturzprotokoll** + prozess:Kurzanleitung Ereignisauswertung
- Vernetzung: **Ereignislog ist die Quelle** — jeder erfasste Sturz wird hier zum lebenden Beleg und speist QB1.2.1 (Sturzrisiko-Beherrschung) + QB5.6.3 (CIRS/kritische Ereignisse). Leistungs-Relevanz: immer.
- Fachlicher Check: **Relevanz-Hinweis** — systematische Ereignis-/Fehlerauswertung ist primär **QB5.6.3 (Risikomanagement/CIRS)**; im personenbezogenen QB1 zählt v. a., dass auf das *konkrete* Ereignis reagiert wurde. Doppelnutzung wie QB1.3.1.
- Fehlende Vorlage? Nein (`sturzprotokoll`, `cirs_meldebogen` vorhanden).

## QA 1.1/1.3-nah — Erstgespräch & Versorgungsplanung (Seed-Aspekt QB1.4)

> Im amtlichen Instrument ist „Versorgungsplanung" **nicht** eigener QB1-Aspekt, sondern
> Bestandteil von QA 1.1 (Planung/Vereinbarung von Maßnahmen) und fließt in QB2 (Leistungs-
> erbringung) ein. Seed-QB1.4 wird daher hier als Planungs-Fundament geführt (Relevanz-Hinweis je Item).

### QB1.4.1 — Strukturiertes Erstgespräch
- Amtlich heute (Seed): „Wird ein strukturiertes Erstgespräch durchgeführt und dokumentiert?"
- NEU – objektive Frage(n): „Wie läuft Ihr Erstgespräch mit einer neuen versorgten Person ab?"
- Optionen:
   • Festes Erstgespräch mit Leitfaden/Protokoll → signal: stark · aktion: nachweis:Erstgespräch-Protokoll
   • Gespräch findet statt, ohne festen Leitfaden → signal: teil · aktion: dokument:**aufnahmebogen** + prozess:Erstgesprächs-Leitfaden
   • Informationen nebenbei beim ersten Einsatz → signal: offen · aktion: dokument:**pflegeanamnese** + prozess:strukturiertes Erstgespräch etablieren
   • Noch kein fester Ablauf → signal: offen · aktion: dokument:**aufnahmebogen** + dokument:**pflegeanamnese**
- Vernetzung: deckt sich stark mit QB1.1.1/1.1.3 → eine Antwort befüllt alle drei vor; Relevanzfenster < 6 Monate (wie QA 1.1). Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1a S. 49–50 — geprüft wird strukturierte Informationssammlung + Partizipation, nicht das Etikett „Erstgespräch". Kein eigener Score → in QA 1.1 einrechnen.
- Fehlende Vorlage? Nein. (Optional künftig: dediziertes „Erstgesprächs-Protokoll" — derzeit über `aufnahmebogen`+`pflegeanamnese` abgedeckt; keine dringende Lücke.)

### QB1.4.2 — Pflegeziele & Maßnahmen aus Erstgespräch
- Amtlich heute (Seed): „Werden aus dem Erstgespräch konkrete Pflegeziele und Maßnahmen abgeleitet?"
- NEU – objektive Frage(n): „Wie werden aus den Erstinformationen konkrete Ziele und Maßnahmen?"
- Optionen:
   • Schriftliche Pflegeplanung mit Zielen & Maßnahmen (PESR o. ä.) → signal: stark · aktion: nachweis:**pflegeplanung**
   • Maßnahmen vereinbart, Ziele nur knapp → signal: teil · aktion: dokument:**pflegeplanung**
   • Leistungen erbracht ohne schriftliche Planung → signal: offen · aktion: dokument:**pflegeplanung** + prozess:Planung an Erstgespräch koppeln
   • Noch keine strukturierte Planung → signal: offen · aktion: dokument:**pflegeplanung** + dokument:**leistungsnachweis**
- Vernetzung: auto-belegt durch erzeugte `pflegeplanung`; Frage↔Frage: gemeinsam mit QB1.2.5 (Risiken→Maßnahme) und QB2 (Leistungserbringung). Leistungs-Relevanz: immer.
- Fachlicher Check: amtlich Teil von QA 1.1 (Planung/Vereinbarung); Vertiefung in QB2. Kein eigener QB1-Score.
- Fehlende Vorlage? Nein.

### QB1.4.3 — Person aktiv in Planung einbezogen (Partizipation)
- Amtlich heute (Seed): „Wird die versorgte Person (bzw. Bezugsperson) aktiv in die Versorgungsplanung einbezogen?"
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass die versorgte Person bei ihrer Planung mitredet?"
- Optionen:
   • Planung wird mit der Person besprochen & unterschrieben → signal: stark · aktion: nachweis:Unterschrift/Gesprächsvermerk in **pflegeplanung**
   • Wünsche werden erfragt, Beteiligung nicht dokumentiert → signal: teil · aktion: dokument:**pflegeplanung** + prozess:Beteiligung dokumentieren
   • Planung erfolgt überwiegend intern → signal: offen · aktion: prozess:Person/Bezugsperson aktiv einbinden
   • Noch kein fester Ablauf → signal: offen · aktion: dokument:**pflegeanamnese** (Präferenzteil) + prozess:Partizipations-Routine
- Vernetzung: stark gekoppelt an QB1.1.3 (Wünsche) → eine starke Antwort dort hebt diese auf mind. `teil`. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1a S. 50 (Leitfrage 1.1.2) — Partizipation ist amtlicher Kern, passt zur Personenzentrierungs-Neuerung 2026. Kein eigener Score, fließt in QA 1.1.
- Fehlende Vorlage? Nein.

### QB1.4.4 — Planung regelmäßig aktualisiert
- Amtlich heute (Seed): „Wird die Versorgungsplanung regelmäßig aktualisiert und an veränderte Bedarfe angepasst?"
- NEU – objektive Frage(n): „Wann und wie aktualisieren Sie die Pflegeplanung?"
- Optionen:
   • Bei jeder relevanten Veränderung **und** in festen Abständen, mit Datum → signal: stark · aktion: nachweis:datierte Revisionen in **pflegeplanung**
   • Bei Veränderungen, aber ohne festes Intervall → signal: teil · aktion: prozess:Revisionsintervall festlegen
   • Nur anlasslos/selten → signal: offen · aktion: dokument:**pflegeplanung** + prozess:Aktualisierungs-Rhythmus
   • Noch keine laufende Aktualisierung → signal: offen · aktion: dokument:**pflegeplanung** + prozess:Erinnerungs-/Wiedervorlage
- Vernetzung: **Folgefrage-Muster** wie im Konzept (§3 „In welchen Abständen?"). Auto-Aufgabe „laufend zu erledigen" aus Intervall → Ereignis-/Aufgabenliste. Leistungs-Relevanz: immer.
- Fachlicher Check: Aktualität ist amtlich über die Maßnahmen-Wirksamkeit und Reaktion auf Veränderungen (QA 1.3) abgebildet; Datum/Revision = klassischer Doku-Nachweis. Korrekt.
- Fehlende Vorlage? Nein.

---

# TEIL 1b — Ambulante Betreuungsdienste (QB1)

> **Grundunterschied (fachlich tragend):** Personal nach § 53b SGB XI, **keine examinierten
> Pflegefachkräfte**, **keine Behandlungspflege**. QB1 1b ist **rein beobachtungs- und
> kommunikationsbasiert** — *keine* klinischen Skalen, *keine* ärztlichen Maßnahmen. Amtlich
> identische 3-QA-Struktur (1.1/1.2/1.3), aber **schlankere Leitfragen**:
> - **1.1** hat in 1b nur **2** Leitfragen (struktur. Infosammlung + Befragung der Person) — die
>   1a-Leitfrage 3 „Medikation/Behandlungsverläufe" **entfällt** (kein HKP-Kontext).
> - **1.2** hat in 1b nur **3** Leitfragen (erkennen · in Betreuungsplanung berücksichtigen ·
>   aufzeigen inkl. Vermeidungsmöglichkeiten). Die separate 1a-Leitfrage 4 „beraten" ist in 1b in
>   das „Aufzeigen" integriert. Beispielrisiko amtlich nur „z. B. Sturzgefahr" — Dekubitus/Schmerz
>   werden **nicht** als offenkundige 1b-Risiken genannt.
> - **1.3** wortgleich zu 1a (Destabilisierung), Begriff „Versorgungsbereitschaft" statt
>   „Pflegebereitschaft".
> Stichprobe 1b: **6 Personen** (5× PG 2/3, 1× PG 4/5), ohne Mobilitäts-/Kognitions-Matrix.
> Template-Hinweis: 1b nutzt `betreuungsplanung_1b` und `betreuungsverlaufsdokumentation` statt
> `pflegeplanung`/HKP-Doku.

## QA 1.1 — Aufnahmemanagement (Seed-Aspekt QB1.1, 1b)

### QB1.1.1 (1b) — Strukturierte Aufnahme (betreuungsrelevant)
- Amtlich heute (Seed): „Werden bei der Aufnahme alle betreuungsrelevanten Informationen strukturiert erfasst?"
- NEU – objektive Frage(n): „Wie sammeln Sie bei einer neuen betreuten Person die betreuungsrelevanten Informationen (Bedarf, Biographie, Interessen)?"
- Optionen:
   • Fester Aufnahme-/Biographiebogen → signal: stark · aktion: nachweis:Aufnahme-/Biographiebogen
   • Eigenes Formular, ohne festen Aufbau → signal: teil · aktion: dokument:**aufnahmebogen** + dokument:**pflegeanamnese**
   • Frei im Verlauf notiert → signal: offen · aktion: dokument:**aufnahmebogen** + prozess:Aufnahme-Routine
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:**aufnahmebogen** + dokument:**pflegeanamnese** + prozess:Kurzanleitung Erstaufnahme
- Vernetzung: auto-befüllbar aus Stammdaten/erzeugtem Bogen; Relevanzfenster < 6 Monate. Beantwortet QB1.1.3 (Interessen) + QB1.4.1 vor. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1b S. 34–35 — gleiche Struktur-Logik wie 1a, aber **Betreuungs**-Fokus (kein Pflege-/Medikationsschwerpunkt). `pflegeanamnese` ist im Code „Pflege-/Betreuungsanamnese" → für 1b geeignet.
- Fehlende Vorlage? Nein.

### QB1.1.2 (1b) — Vorbefunde / Gesundheitsinfos berücksichtigt
- Amtlich heute (Seed): „Werden vorhandene Vorbefunde und Informationen zu Erkrankungen bei der Aufnahme berücksichtigt?"
- NEU – objektive Frage(n): „Wie berücksichtigen Sie vorhandene Gesundheits-/Vorinformationen für die Betreuung?"
- Optionen:
   • Relevante Infos werden erfragt & in der Betreuungsplanung berücksichtigt → signal: stark · aktion: nachweis:Eintrag in **betreuungsplanung_1b**
   • Wir übernehmen, was mitgebracht wird → signal: teil · aktion: dokument:**pflegeanamnese** + prozess:Checkliste relevanter Vorinfos
   • Nur mündlich, kaum dokumentiert → signal: offen · aktion: dokument:**pflegeanamnese**
   • Selten relevant → signal: n.z. (keine Aufnahme/KH < 6 Mon.)
- Vernetzung: gekoppelt an QB1.3.2 (Veränderungen kommunizieren) + Kooperation Pflegedienst/Arzt. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1b S. 35 — **bewusst schlanker** als 1a: nur „für die Betreuungssituation relevante" Diagnosen, **keine** Medikations-/Behandlungsverlaufs-Leitfrage. Korrektur ggü. Seed-`help_text`, der „Gesundheitsinformationen für die Betreuungsplanung" zu breit fasst — Betreuungsdienst wertet **nicht** medizinisch aus, sondern gibt weiter.
- Fehlende Vorlage? Nein.

### QB1.1.3 (1b) — Gewohnheiten, Interessen, Präferenzen
- Amtlich heute (Seed): „Sind die individuellen Gewohnheiten, Interessen und Präferenzen der betreuten Person dokumentiert?"
- NEU – objektive Frage(n): „Wie halten Sie Lebensgeschichte, Interessen und Gewohnheiten der betreuten Person fest?"
- Optionen:
   • Biographiebogen, in der Betreuung aktiv genutzt → signal: stark · aktion: nachweis:Biographiebogen + Bezug in **betreuungsplanung_1b**
   • Bei Aufnahme erfasst, selten aktualisiert → signal: teil · aktion: dokument:**pflegeanamnese**
   • Einzelne Notizen → signal: offen · aktion: dokument:**pflegeanamnese**
   • Noch nicht systematisch → signal: offen · aktion: dokument:**pflegeanamnese** + dokument:**stammblatt**
- Vernetzung: zentral für 1b — Biographie speist QB2.1 (Tagesstruktur), QB2.3 (kognitive Förderung), QB1.4.3. Eine starke Antwort hebt mehrere QB2-1b-Items. Leistungs-Relevanz: immer (Kern der Betreuung).
- Fachlicher Check: QPR 1b — Personenzentrierung über Biographie ist in der Betreuung besonders gewichtig. Korrekt in QA 1.1.
- Fehlende Vorlage? Nein.

### QB1.1.4 (1b) — Schweigepflichtentbindung / Einwilligung
- Amtlich heute (Seed): „Liegt eine aktuelle Schweigepflichtentbindung oder Einwilligung zur Informationsweitergabe vor?"
- NEU – objektive Frage(n): „Wie regeln Sie die Einwilligung zur Datenweitergabe an Angehörige/Behörden?"
- Optionen (analog 1a): unterschrieben für alle → stark · nachweis:Einwilligung · / Vordruck, lückenhaft → teil · dokument:**einwilligungsdokument** · / mündlich → offen · dokument:**einwilligungsdokument** · / kein Vordruck → offen · dokument:**einwilligungsdokument** + prozess:Datenschutz bei Aufnahme
- Vernetzung: gekoppelt an QB5.6.4 (1b Datenschutz). Leistungs-Relevanz: immer.
- Fachlicher Check: **Relevanz-Hinweis** identisch zu 1a — kein eigener QB1-Aspekt im Prüfbogen A; Signal QB5.6.4 zuordnen. `einwilligungsdokument` = ENTWURF-Disclaimer. Auch hier: in `item_template_map._MAP_1B` QB1.1.4 **nicht** hinterlegt → `["einwilligungsdokument"]` ergänzen.
- Fehlende Vorlage? Nein.

## QA 1.2 — Risiken und Gefahren (Seed-Aspekt QB1.2, 1b) — **beobachtungsbasiert**

### QB1.2.1 (1b) — Sturzrisiko erkennen & im Betreuungsplan berücksichtigen
- Amtlich heute (Seed): „Wird das Sturzrisiko bei allen betreuten Personen erfasst und im Betreuungsplan berücksichtigt?"
- NEU – objektive Frage(n): „Wie gehen Sie vor, wenn Ihnen ein **Sturzrisiko** auffällt (unsicherer Gang, Stolperfallen)?"
- Optionen:
   • Erkennen, im Betreuungsplan berücksichtigen, Person/Angehörige darauf hinweisen → signal: stark · aktion: nachweis:Eintrag in **betreuungsplanung_1b** + Hinweisvermerk
   • Erkennen & mündlich hinweisen, knapp dokumentiert → signal: teil · aktion: dokument:**betreuungsverlaufsdokumentation**
   • Wir nutzen einen einfachen Risiko-Hinweisbogen → signal: stark · aktion: nachweis:**risikoassessment_bogen** (beobachtungsbasiert)
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:**risikoassessment_bogen** + dokument:**betreuungsplanung_1b** + prozess:Verfahrensregel „offenkundige Risiken"
- Vernetzung: auto-belegt durch `betreuungsplanung_1b`/`betreuungsverlaufsdokumentation`; Sturzereignisse aus Ereignislog als lebender Beleg. Frage↔Frage: gemeinsame Routine-Frage QB1.2.4. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1b S. 38 nennt explizit „z. B. Sturzgefahr" als offenkundiges gesundheitsbedingtes Risiko — **ohne** gesonderte Assessmentschritte. `risikoassessment_bogen` nur als *optionaler* Beleg, nie Pflicht (Betreuungskräfte: keine klinische Skala).
- Fehlende Vorlage? Nein.

### QB1.2.2 (1b) — Dehydration / Mangelernährung erkennen
- Amtlich heute (Seed): „Werden Risiken für Dehydration oder mangelhafte Ernährung bei betreuten Personen erkannt und dokumentiert?"
- NEU – objektive Frage(n): „Was tun Sie, wenn Ihnen auffällt, dass eine betreute Person zu wenig isst/trinkt oder kaum Lebensmittel im Haus sind?"
- Optionen:
   • Erkennen, dokumentieren und an Angehörige/Pflegedienst/Arzt weitergeben → signal: stark · aktion: nachweis:**angehoerigen_kommunikationsprotokoll** / Verlaufseintrag
   • Erkennen & mündlich weitergeben → signal: teil · aktion: dokument:**betreuungsverlaufsdokumentation**
   • Wir notieren es, geben es aber selten weiter → signal: teil · aktion: prozess:Weitergabe an Pflegedienst/Arzt festlegen
   • Kein fester Ablauf → signal: offen · aktion: dokument:**betreuungsverlaufsdokumentation** + prozess:Beobachtungs-/Meldroutine Ernährung
- Vernetzung: gekoppelt an QB2.4.2 (1b Ernährungsversorgung) + QB1.3 (Destabilisierung: keine Lebensmittel im Haus = amtliches D-Beispiel). Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1b — Betreuungsdienst hat **Aufmerksam-machen-Pflicht**, **keine** Behebungspflicht (kein Pflegeauftrag). Korrektur ggü. Seed-`help_text` „auf Probleme aufmerksam machen" → genau richtig, Score über Weitergabe, nicht über Intervention. Amtliches D-Beispiel (1b S. 43): „in der Häuslichkeit keine ausreichenden Lebensmittel mehr".
- Fehlende Vorlage? Nein.

### QB1.2.3 (1b) — Soziale Isolation / psychische Destabilisierung
- Amtlich heute (Seed): „Wird das Risiko sozialer Isolation oder psychischer Destabilisierung systematisch eingeschätzt?"
- NEU – objektive Frage(n): „Wie nehmen Sie wahr und reagieren Sie, wenn sich eine betreute Person zunehmend zurückzieht, vereinsamt oder psychisch verändert wirkt?"
- Optionen:
   • Wir beobachten gezielt, dokumentieren Veränderungen und reagieren (Angebote, Weitergabe) → signal: stark · aktion: nachweis:**betreuungsverlaufsdokumentation** + Maßnahme in **betreuungsplanung_1b**
   • Wir bemerken es und sprechen es im Team/mit Angehörigen an → signal: teil · aktion: dokument:**angehoerigen_kommunikationsprotokoll**
   • Eher anlassbezogen, ohne festen Blick darauf → signal: offen · aktion: dokument:**betreuungsverlaufsdokumentation** + prozess:soziale/psychische Beobachtung verankern
   • Noch kein Vorgehen → signal: offen · aktion: dokument:**betreuungsplanung_1b** + prozess:Routine „soziale Teilhabe/Stimmung"
- Vernetzung: **1b-Spezifikum** — direkt an QB2.2 (soziale Teilhabe) und QB2.5 (psychosoziales Wohlbefinden) gekoppelt; eine starke Antwort speist beide. Leistungs-Relevanz: immer (Kernrisiko der Betreuung).
- Fachlicher Check: Soziale Isolation ist in 1b das betreuungsspezifisch wichtigste offenkundige Risiko (Fachgrundlagen §2 QB1). Amtlich unter „verhaltensbedingte/gesundheitsbedingte Risiken" (psychische Problemlagen, QPR 1b S. 38) subsumierbar. „Systematisch einschätzen" im Seed bitte als **strukturiert beobachten** verstehen, nicht als Skala.
- Fehlende Vorlage? Nein. (Optional künftig: „Beobachtungsbogen soziale Teilhabe/Stimmung" als 1b-Mehrwert — derzeit über `betreuungsverlaufsdokumentation` abbildbar; **niedrige Priorität**.)

### QB1.2.4 (1b) — Erkannte Risiken im Betreuungsplan mit Maßnahmen (Routine)
- Amtlich heute (Seed): „Werden erkannte Risiken im Betreuungsplan dokumentiert und mit Maßnahmen hinterlegt?"
- NEU – objektive Frage(n) (**zentrale Routine-Frage 1b**): „Wenn Sie ein Risiko bemerken — was passiert dann?" (Mehrfachauswahl)
- Optionen:
   • Es wird als Maßnahme im Betreuungsplan verankert → signal: stark · aktion: nachweis:Maßnahme in **betreuungsplanung_1b**
   • Person/Angehörige werden darauf hingewiesen → signal: stark · aktion: nachweis:**angehoerigen_kommunikationsprotokoll**
   • Im Team besprochen, aber nicht im Plan verankert → signal: teil · aktion: dokument:**betreuungsplanung_1b** + prozess:Risiko→Maßnahme verknüpfen
   • Meist unverbunden / kein Ablauf → signal: offen · aktion: dokument:**betreuungsplanung_1b** + dokument:**betreuungsverlaufsdokumentation** + prozess:Verfahrensregel „Risiko→Maßnahme→Hinweis"
- Vernetzung: **Schlüssel-Inferenz 1b** — beantwortet QB1.2.1–1.2.3 (Reaktionsteil) + QB1.4.2 vor; auto-belegt durch `betreuungsplanung_1b`. Leistungs-Relevanz: immer.
- Fachlicher Check: bündelt amtliche 1b-Leitfragen 1.2.2 (Berücksichtigung) + 1.2.3 (Aufzeigen/Vermeidung) — Score-Träger von QA 1.2 (QPR 1b S. 38–40).
- Fehlende Vorlage? Nein.

## QA 1.3 — Destabilisierung (Seed-Aspekt QB1.3, 1b)

### QB1.3.1 (1b) — Verfahren bei akuten Krisen/Verschlechterungen
- Amtlich heute (Seed): „Gibt es ein festgelegtes Verfahren für den Umgang mit akuten Krisen oder Verschlechterungen?"
- NEU – objektive Frage(n): „Was tun Ihre Betreuungskräfte bei einer akuten Krise oder plötzlichen Verschlechterung?"
- Optionen:
   • Schriftlicher Notfall-/Krisenplan, allen bekannt (inkl. wann Pflegedienst/Arzt/112) → signal: stark · aktion: nachweis:**notfallplan**
   • Mündlich eingespielt, nicht verschriftlicht → signal: teil · aktion: dokument:**notfallplan** + prozess:Krisenwege verschriftlichen
   • Uneinheitlich → signal: offen · aktion: dokument:**notfallplan**
   • Noch kein Verfahren → signal: offen · aktion: dokument:**notfallplan** + prozess:Kurzanleitung Krisenkette
- Vernetzung: **Relevanz-Hinweis** — wie 1a eher QB5-organisatorisch; in 1b besonders wichtig, weil Betreuungskräfte **nicht** medizinisch handeln dürfen → Verfahren = „erkennen & richtig eskalieren". Speist QB5. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1b QA 1.3 (S. 41–43). 1b-Pointe: Eskalation an Dritte ist die Kernkompetenz, nicht Eigenintervention.
- Fehlende Vorlage? Nein (`notfallplan` vorhanden).

### QB1.3.2 (1b) — Veränderungen dokumentieren & kommunizieren
- Amtlich heute (Seed): „Werden Veränderungen des Befindens oder Verhaltens zeitnah dokumentiert und kommuniziert?"
- NEU – objektive Frage(n): „Wie halten Sie Veränderungen im Befinden/Verhalten fest und an wen geben Sie sie weiter?"
- Optionen:
   • Verlaufsdoku + fester Weg an Pflegedienst/Arzt/Angehörige → signal: stark · aktion: nachweis:**betreuungsverlaufsdokumentation** + **angehoerigen_kommunikationsprotokoll**
   • Wir geben zuverlässig weiter, dokumentieren knapp → signal: teil · aktion: dokument:**betreuungsverlaufsdokumentation**
   • Eher mündlich/anlassbezogen → signal: teil · aktion: dokument:**angehoerigen_kommunikationsprotokoll**
   • Kein fester Ablauf → signal: offen · aktion: dokument:**betreuungsverlaufsdokumentation** + prozess:Beobachtung→Weitergabe-Standard
- Vernetzung: auto-belegt durch Verlaufsdoku; gekoppelt an QB1.2.3 (psychische Veränderung) + QB2.3.4-1b (kognitive Verschlechterung kommunizieren). Leistungs-Relevanz: immer.
- Fachlicher Check: amtlich Kern der Destabilisierungs-Reaktion; Doku-Lücke bei nachweislicher Weitergabe = B, nicht C.
- Fehlende Vorlage? Nein.

### QB1.3.3 (1b) — Information an Angehörige/Pflegedienst/Arzt
- Amtlich heute (Seed): „Werden bei relevanten Veränderungen Angehörige, Pflegedienste oder Ärzte informiert?"
- NEU – objektive Frage(n): „Wie organisieren Sie die Information an Angehörige, Pflegedienst oder Arzt bei relevanten Veränderungen?"
- Optionen:
   • Fester, dokumentierter Kommunikationsweg → signal: stark · aktion: nachweis:**angehoerigen_kommunikationsprotokoll**
   • Wir informieren zuverlässig, dokumentieren selten → signal: teil · aktion: dokument:**angehoerigen_kommunikationsprotokoll**
   • Nur in Ausnahmefällen → signal: offen · aktion: prozess:Informations-/Kooperationswege festlegen
   • Kein fester Ablauf → signal: offen · aktion: dokument:**angehoerigen_kommunikationsprotokoll** + prozess:Kooperationsroutine
- Vernetzung: speist QB4.1 (1b Angehörige) + Destabilisierungs-Aufzeigen. Auto-belegt durch Kommunikationsprotokoll. Leistungs-Relevanz: immer (Kooperation = 1b-Kernpflicht, da kein eigener Pflege-/Arztauftrag).
- Fachlicher Check: QPR 1b S. 42 (LF2: Aufzeigen von Möglichkeiten, Einbeziehung weiterer Personen/teilstationärer Angebote). Korrekt als Kommunikations-/Kooperationsnachweis.
- Fehlende Vorlage? Nein.

## QA 1.1-nah — Erstgespräch & Betreuungsplanung (Seed-Aspekt QB1.4, 1b)

> Wie 1a: amtlich Teil von QA 1.1 (Planung/Vereinbarung), kein eigener Score. 1b nutzt
> `betreuungsplanung_1b` (§ 36 SGB XI) statt `pflegeplanung`.

### QB1.4.1 (1b) — Strukturiertes Erstgespräch
- Amtlich heute (Seed): „Wird ein strukturiertes Erstgespräch durchgeführt und dokumentiert?"
- NEU – objektive Frage(n): „Wie läuft Ihr Erstgespräch mit einer neuen betreuten Person ab?"
- Optionen: Festes Gespräch mit Leitfaden/Protokoll → stark · nachweis:Erstgesprächs-Protokoll · / ohne Leitfaden → teil · dokument:**aufnahmebogen** + prozess:Leitfaden · / nebenbei → offen · dokument:**pflegeanamnese** + prozess:Erstgespräch etablieren · / kein Ablauf → offen · dokument:**aufnahmebogen** + dokument:**pflegeanamnese**
- Vernetzung: deckt QB1.1.1/1.1.3 mit ab; Relevanzfenster < 6 Monate. Leistungs-Relevanz: immer.
- Fachlicher Check: QPR 1b S. 34–35 — strukturierte Infosammlung + Partizipation, kein Etikett. In QA 1.1 einrechnen.
- Fehlende Vorlage? Nein.

### QB1.4.2 (1b) — Betreuungsziele & Maßnahmen aus Erstgespräch
- Amtlich heute (Seed): „Werden aus dem Erstgespräch individuelle Betreuungsziele und Maßnahmen abgeleitet?"
- NEU – objektive Frage(n): „Wie werden aus den Erstinformationen konkrete Betreuungsziele und -maßnahmen?"
- Optionen: Schriftlicher Betreuungsplan mit Zielen/Maßnahmen → stark · nachweis:**betreuungsplanung_1b** · / Maßnahmen ja, Ziele knapp → teil · dokument:**betreuungsplanung_1b** · / Leistungen ohne Plan → offen · dokument:**betreuungsplanung_1b** + prozess:Plan an Erstgespräch koppeln · / keine Planung → offen · dokument:**betreuungsplanung_1b** + dokument:**leistungsnachweis**
- Vernetzung: auto-belegt durch `betreuungsplanung_1b`; gemeinsam mit QB1.2.4 + QB2-1b. Leistungs-Relevanz: immer.
- Fachlicher Check: amtlich QA 1.1; Vertiefung QB2-1b. Kein eigener Score.
- Fehlende Vorlage? Nein.

### QB1.4.3 (1b) — Person aktiv einbezogen (Partizipation/Selbstbestimmung)
- Amtlich heute (Seed): „Wird die betreute Person (bzw. Bezugsperson) aktiv in die Betreuungsplanung einbezogen?"
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass die betreute Person bei ihrer Betreuung mitbestimmt?"
- Optionen: Plan besprochen & unterschrieben → stark · nachweis:Unterschrift in **betreuungsplanung_1b** · / Wünsche erfragt, nicht dokumentiert → teil · dokument:**betreuungsplanung_1b** + prozess:Beteiligung dokumentieren · / überwiegend intern → offen · prozess:aktiv einbinden · / kein Ablauf → offen · dokument:**pflegeanamnese** + prozess:Partizipations-Routine
- Vernetzung: stark an QB1.1.3 (Biographie/Interessen) + QB4.4 (Selbstbestimmung) gekoppelt. Leistungs-Relevanz: immer.
- Fachlicher Check: Selbstbestimmung ist in der Betreuung zentral (Personenzentrierung). Amtlich QA 1.1 (Befragung der Person). Korrekt.
- Fehlende Vorlage? Nein.

### QB1.4.4 (1b) — Betreuungsplan regelmäßig überprüft
- Amtlich heute (Seed): „Wird der Betreuungsplan regelmäßig überprüft und an veränderte Bedarfe angepasst?"
- NEU – objektive Frage(n): „Wann und wie überprüfen/aktualisieren Sie den Betreuungsplan?"
- Optionen: bei Veränderung **und** festen Abständen, datiert → stark · nachweis:datierte Revisionen in **betreuungsplanung_1b** · / bei Veränderung, ohne Intervall → teil · prozess:Revisionsintervall festlegen · / anlasslos/selten → offen · dokument:**betreuungsplanung_1b** + prozess:Rhythmus · / keine laufende Aktualisierung → offen · dokument:**betreuungsplanung_1b** + prozess:Wiedervorlage
- Vernetzung: Folgefrage-Intervall → „laufend zu erledigen"-Aufgabe. Leistungs-Relevanz: immer.
- Fachlicher Check: Aktualität über QA 1.3 (Reaktion auf Veränderung) abgebildet; Datum/Revision = Doku-Nachweis. Korrekt.
- Fehlende Vorlage? Nein.

---

## Zusammenfassung QB1

**Items abgedeckt:** 1a: 17 Seed-Items (QB1.1.1–4, QB1.2.1–5, QB1.3.1–4, QB1.4.1–4). 1b: 15
Seed-Items (QB1.1.1–4, QB1.2.1–4, QB1.3.1–3, QB1.4.1–4). **Summe 32 Item-Einheiten**, alle mit
objektiver Frage(n) + fragenspezifischen Optionen (signal+aktion) + Vernetzung + Fachcheck.

**Größter fachlicher Befund / Risiko (blockierend für Synthese):** Der **Seed-Katalog QB1 weicht
strukturell vom amtlichen Prüfinstrument ab**. Amtlich hat QB1 (1a *und* 1b) **nur 3
Qualitätsaspekte** (1.1 Aufnahme · 1.2 Risiken/Gefahren · 1.3 Destabilisierung) und prüft Risiken
**offenkundig, ausdrücklich ohne gesonderte Assessmentschritte**. Unsere Items QB1.2.1–1.2.4
verlangen jedoch **validierte klinische Skalen** (STRATIFY/Braden/MNA/BESD) — das ist die
*stationäre* bzw. *Leistungs*-Systematik (QB2/QB3) und in QB1 **falsch verortet**, besonders kritisch
für **1b**, wo Betreuungskräfte (§ 53b) keine Skalen anwenden dürfen. **Empfehlung:** QB1-Optionen
wie oben auf „erkennen → in Planung berücksichtigen → aufzeigen → (1a) beraten" umstellen; Skalen
nur als *optionalen Stärke-Beleg* führen; thematisch fehlplatzierte Seed-Items (Schmerz, Notfall-VA,
Sturzanalyse, Schweigepflicht) als „Relevanz-Hinweis: Score zu QB2/QB3/QB5" markieren statt im
QB1-Score zu zählen. Zweites Risiko: das **A-trotz-keine-Konsequenz** und **B-trotz-Doku-Lücke**-
Prinzip (Fachhandeln ≥ Papier) muss die Ableitungs-Engine abbilden, sonst entstehen falsche
„Rot"-Signale (genau der Geburtsfehler, den das Redesign behebt).

**Fehlende Vorlagen:** **Keine harte Lücke.** Alle Optionen mappen auf existierende REGISTRY-IDs
(`aufnahmebogen`, `pflegeanamnese`, `stammblatt`, `einwilligungsdokument`, `risikoassessment_bogen`,
`beratungsprotokoll_risiken`, `hautbefund_verlaufsbogen`, `schmerzprotokoll`, `sturzprotokoll`,
`notfallplan`, `pflegeplanung`, `leistungsnachweis`, `arzt_kommunikationsblatt`,
`angehoerigen_kommunikationsprotokoll`, `betreuungsplanung_1b`, `betreuungsverlaufsdokumentation`,
`cirs_meldebogen`). **Optionale künftige Mehrwert-Vorlagen** (niedrige Priorität, derzeit
substituierbar): „Erstgesprächs-Protokoll", „Ernährungs-/Trink-Beobachtungsblatt",
„Beobachtungsbogen soziale Teilhabe/Stimmung (1b)". **Mapping-Lücke (kein neues Template, nur
Eintrag):** QB1.1.4 in `item_template_map` (_MAP_1A **und** _MAP_1B) ergänzen → `["einwilligungsdokument"]`.

**Vernetzungs-Highlights:** (1) Eine **Risiko-Routine-Frage** (QB1.2.5 / 1b QB1.2.4) trägt den
QA-1.2-Score und befüllt 1.2.1–1.2.4 vor. (2) **Stammdaten/Klientenprofil** (Mobilität, Kognition,
Pflegegrad, HKP/AKI/pHKP) steuern Relevanz & Stichprobenlogik. (3) **Ereignislog**
(Stürze/Zwischenfälle) ist *lebender Beleg* für QB1.2/QB1.3 und speist QB5.6.3. (4) Das
**6-Monats-Fenster** schaltet QA 1.1 / Erstgespräch-Items als `n.z.`. (5) Erzeugte Dokumente koppeln
zurück als „belegt".

## HEART-/Mehrwert-Hypothese
- **Happiness/Honesty:** Statt „Nutzen Sie STRATIFY? [A–D]" (was 90 % unehrlich mit A beantworten,
  obwohl ambulant kaum jemand Skalen führt) fragt das System „Wie gehen Sie mit einem erkennbaren
  Sturzrisiko um?" — eine Frage, auf die *jeder* Dienst eine wahre, **nicht selbst-belastende**
  Antwort hat. Das senkt die „Ja"-Verzerrung genau dort, wo der Seed sie heute maximal erzeugt
  (klinische Skalen-Items).
- **Engagement/Task success:** Jede „offen"-Antwort liefert sofort das passende Dokument
  (`beratungsprotokoll_risiken`, `risikoassessment_bogen`, `notfallplan`) + einen Prozess-Satz —
  aus der Bestandsaufnahme wird direkt prüfungsfertiger Output, ohne Mehrarbeit.
- **Fachliche Wahrheit als Mehrwert:** Weil die Optionen exakt der MD-Logik („offenkundig erkennen
  → berücksichtigen → aufzeigen/beraten") folgen, ist die abgeleitete Bereitschaft erstmals
  **prognostisch valide** für die echte A/B/C/D-Bewertung — der Report sagt etwas Wahres über die
  Prüfung voraus, statt eine geschönte Selbstnote zu spiegeln. Genau das ist der „extreme Mehrwert"
  des intelligenten, vernetzten Systems aus dem Konzept (§6a).
