# QB5 — Organisatorische & einrichtungsbezogene Aspekte: QM & Hygiene (1a + 1b)

> Planungs-Agent QB5. Rahmen: `docs/redesign-plan/00-uebersicht.md` (Design-Regeln 1–6 + Ausgabeformat). Vision: `docs/qpr-readiness-redesign-konzept.md`. NUR Plan, kein Code.
> Quelle der amtlichen Items: `apps/backend/seed/checklists/qpr_2026_teil_1a.yaml` + `_1b.yaml` (jeweils QB5: 6 Aspekte, 20 Items).

## 0. Vorbemerkung — Charakter von QB5 und Konsequenzen fürs Design

QB5 ist im heutigen Modell **durchgängig binär** (`bewertungstyp=binaer`, akzeptiert `{ja, nein, tnz, offen, nicht_zutreffend}` — Beleg `apps/backend/app/api/readiness.py:37`, Default in `apps/backend/app/models/checklist.py:75` = ABCD, QB5 wird im Katalog auf `binaer` gesetzt). Genau hier ist die Sozialerwünschtheits-Verzerrung am stärksten: „Gibt es einen Hygieneplan? [ja/nein]" → **alle kreuzen ja**. Drei Tester (Pohl QB5.1.1/5.2.2, Nowak/Aydin QB5.3.4) belegen das. Der Umbau ersetzt jedes ja/nein durch **objektive, nachweis-verankerte Fragen mit fragenspezifischen Optionen** — gefragt wird der *Stand/das Datum/der konkrete Beleg*, nicht „ja/nein".

**QB5 ist der am dichtesten vernetzte Bereich.** Drei Auto-Befüll-Quellen existieren bereits im Code und werden hier konsequent verdrahtet:
- **Mitarbeiterstamm** (`StaffMember`) → `staff_qualification_check.py` prüft heute QB5.3.1/.2/.3/.6 (1a) bzw. QB3.3.1–.4 (1b) automatisch gegen Funktionen/UE/Berufsjahre. → speist QB5.2 (Qualifikation) UND QB5.3 (Leitung) UND QB5.5 (qualifikationsgerechte Besetzung).
- **Leitlinien-Bibliothek** (`leitlinien_library.py`, `LIBRARY_RESOURCES`) → KRINKO/RKI an Hygiene-Items, DNQP an QM/Pflegeprozess-Items.
- **Dokumenten-Generator** (`document_generator.py` REGISTRY) → fast jedes QB5-Item hat bereits eine passende Vorlage (hygieneplan, qm_handbuch, fortbildungsplan, einarbeitungskonzept, stellenbeschreibung, organigramm, qualifikationsmatrix, verfahrensanweisung_sop, massnahmen_evaluierungsbogen, desinfektionsplan, beschwerdeformular, cirs_meldebogen, datenschutzkonzept, fortbildungsnachweis_register, leitlinien_nutzungsnachweis, dienst_tourenplan, hygiene_begehungsprotokoll_1b).

### ⚠ Reconciliation-Befund (für Architektur + Synthese, blockiert sonst die Vernetzung)
Die **Item-Codes im YAML-Katalog stimmen NICHT mit den Codes in `item_template_map.py`, `staff_qualification_check.py`, `leitlinien_library.py` überein.**
- **YAML (amtlich, maßgeblich)**: QB5 hat 6 Aspekte — QB5.1 (QM-Handbuch, .1–.3), QB5.2 (Personalqualifikation/Fortbildung, .1–.4), QB5.3 (Verantwortliche Pflegefachperson/Betreuungsleitung, .1–.3), QB5.4 (Hygiene, .1–.3), QB5.5 (Dienst-/Tourenplanung, .1–.3), QB5.6 (Beschwerde-/Risiko-/Datenschutz, .1–.4). = **20 Items** in 1a UND 1b.
- **Code-Maps (veraltet)**: kennen nur QB5.1.x (bis .5), QB5.2.x (=Hygiene!), QB5.3.x (=Leitung, bis .6). Dort ist „QB5.2" = Hygiene und „QB5.3.6" = Fachkraftquote — eine **andere, ältere Taxonomie**. Außerdem referenziert `staff_qualification_check._CHECKABLE_1A = {QB5.3.1, .3.2, .3.3, .3.6}` — `.3.6` existiert im YAML nicht.
- **1b-Kollision**: In 1b liegt der einrichtungsbezogene Block im YAML unter **QB5** (Titel „Organisatorische…"), in `item_template_map._MAP_1B` + `staff_qualification_check._CHECKABLE_1B` aber unter **QB3**. Das ist ein doppelter Konflikt (QB-Key UND Item-Code).

**Plan-Konsequenz:** Dieses QB5-Dokument folgt **strikt dem YAML** (amtlich). Jede Vernetzungs-/Aktions-Angabe unten nennt die **neuen, YAML-korrekten Codes** und in Klammern den **heute im Code hinterlegten Alt-Code**, damit Architektur die Maps eindeutig re-mappen kann. Das Re-Mapping von `item_template_map`, `staff_qualification_check`, `leitlinien_library` (1a: QB5.2→QB5.4 Hygiene, QB5.3.6→QB5.5.1, Aufnahme der neuen .5/.6-Codes; 1b: QB3.*→QB5.*) ist eine **Architektur-/Migrations-Aufgabe** (vgl. `01-architektur.md`) und Voraussetzung dafür, dass die Auto-Befüllung in QB5 überhaupt trifft.

### Konventionen in diesem Dokument
- `signal ∈ {stark, teil, offen, n.z.}` — vom System abgeleitet, nie vom Nutzer benotet.
- `aktion ∈ {dokument:<template_id>, prozess:<hinweis>, nachweis:<was>}` — Template-IDs sind real existierend (sonst unter „Fehlende Vorlage" markiert).
- **1a vs. 1b**: Inhaltlich identisch, NUR die rechtlichen/personellen Anker unterscheiden sich (Pflegefachperson §71 + §53b-Hilfskräfte vs. Betreuungsleitung §71 Abs.1a + §53b-Betreuungskräfte). Pro Item nur die Differenz ausgewiesen.

---

## Aspekt QB5.1 — QM-System und QM-Handbuch

### QB5.1.1 — Aktuelles, vollständiges QM-Handbuch
- Amtlich heute: „Liegt ein aktuelles, vollständiges QM-Handbuch mit allen relevanten Verfahrensanweisungen vor?" (binaer)
- NEU – objektive Frage(n):
  1. „In welcher Form liegt Ihr QM-Handbuch vor?"
  2. (Folge) „Wann wurde es zuletzt überarbeitet/revisioniert?" [Datum]
- Optionen (fragenspezifisch):
   • Vollständiges Handbuch mit Verfahrensanweisungen, Revisionsstand < 12 Monate → signal: stark · aktion: nachweis:QM-Handbuch + Revisionsdatum in Mappe
   • Handbuch vorhanden, aber Revision > 12 Monate ODER einzelne VAs fehlen → signal: teil · aktion: dokument:qm_handbuch (aktualisieren) + dokument:verfahrensanweisung_sop (Lücken)
   • Nur einzelne Dokumente/Fragmente, kein geschlossenes Handbuch → signal: offen · aktion: dokument:qm_handbuch + prozess:Inhaltsverzeichnis/Struktur aufsetzen
   • Noch kein QM-Handbuch → signal: offen · aktion: dokument:qm_handbuch + Kurzanleitung
- Vernetzung: auto-befüllbar aus erzeugtem Dokument `qm_handbuch` (Generierung → Item „belegt", Revisionsdatum = Erzeugungsdatum); QB5.1.1 ist **Sammel-Klammer** — alle in QB5 erzeugten VAs (hygieneplan, fortbildungsplan, einarbeitungskonzept, datenschutzkonzept …) werden als Kapitel referenziert → ein vollständiges Handbuch *beweist* viele Einzel-Items mit. Stammdaten (Org-Name, Leitung, Software) speisen den Doku-Kopf. Sperrt nichts; **stützt** QB5.1.2/5.1.3 (gelebtes QM).
- Fachlicher Check: QPR-2026 QB5 prüft „internes QM" als gelebtes System, nicht nur Existenz eines Ordners (Fachgespräch gleichrangig zur Dokumentenprüfung, `qpr-fachgrundlagen.md` §3). „Vollständig" ist normativ — die Optionen operationalisieren über *Revisionsdatum* + *Vorhandensein der QPR-relevanten VAs* statt über Selbsturteil „vollständig". Caveat: kein amtlich fixiertes Revisionsintervall für das Gesamthandbuch — 12 Monate ist pragmatische Konvention (an Hygiene-/Fortbildungsjahresrhythmus angelehnt); **Experten-Review:** Intervall bestätigen.
- Fehlende Vorlage? Nein — `qm_handbuch` + `verfahrensanweisung_sop` existieren (beide in `_INDIVIDUAL_TEMPLATES`, also mit Freitext-Individualisierung).

### QB5.1.2 — Interne Audits / Qualitätszirkel regelmäßig + dokumentiert
- Amtlich heute: „Werden interne Audits oder Qualitätszirkel regelmäßig durchgeführt und dokumentiert?" (binaer)
- NEU – objektive Frage(n):
  1. „Welche regelmäßige QM-Maßnahme führen Sie durch — und ist sie dokumentiert?" (Pohl-Reformulierung „Welche dokumentierte QM-Maßnahme nutzen Sie?", _wissensbasis Z.259)
  2. (Folge) „In welchem Abstand?" [monatlich · quartalsweise · jährlich · anlassbezogen · nicht festgelegt]
- Optionen (fragenspezifisch, Mehrfachauswahl):
   • Interne Begehung/Audit mit Protokoll → signal: stark · aktion: nachweis:Auditprotokoll in Mappe
   • Regelmäßige Fallbesprechung/Qualitätszirkel mit Protokoll → signal: stark · aktion: nachweis:Qualitätszirkel-Protokoll
   • QM-Maßnahme findet statt, aber ohne festes Protokoll → signal: teil · aktion: dokument:verfahrensanweisung_sop (Audit-/QZ-Verfahren) + prozess:Protokollvorlage nutzen
   • Noch keine regelmäßige QM-Maßnahme → signal: offen · aktion: dokument:verfahrensanweisung_sop + prozess:Erste Begehung terminieren
- Vernetzung: auto-befüllbar aus **Leitlinien-Bibliothek** (heute `leitlinien_library._LIBRARY_ITEM_MAP_1A["QB5.1.2"]=_ALL_DNQP` — Expertenstandards als fachliche Audit-Grundlage; **Re-Mapping korrekt: QB5.1.2 bleibt QB5.1.2, passt!**); auto-befüllbar aus **Ereignislog** (durchgeführte Fallbesprechungen/Audits als lebender Nachweis); **stützt** QB5.1.3 (aus Audit → Maßnahmen). Leistungs-Relevanz: keine (immer relevant).
- Fachlicher Check: „Regelmäßig" + „dokumentiert" sind die beiden objektiven Anker. QPR wertet gelebtes QM (interne Audits/QZ/Fallbesprechung) als Kern-Nachweis. Korrekt, dass „mindestens eine dokumentierte Maßnahme" als `stark` zählt (Pohl-Vorschlag Z.221). Caveat: kein gesetzlich fixiertes Mindestintervall — Optionen lassen Intervall faktisch erfassen statt zu erzwingen.
- Fehlende Vorlage? **Ja — empfohlen**: dediziertes `auditprotokoll_interne_begehung` + `qualitaetszirkel_protokoll` (heute nur `verfahrensanweisung_sop` als Näherung; `massnahmen_evaluierungsbogen` deckt die *Folge*, nicht das *Audit selbst*). Niedrige Priorität, da SOP-Näherung trägt.

### QB5.1.3 — Verbesserungsmaßnahmen ableiten + Umsetzung kontrollieren (PDCA)
- Amtlich heute: „Werden aus Qualitätsmängeln Verbesserungsmaßnahmen abgeleitet und deren Umsetzung kontrolliert?" (binaer)
- NEU – objektive Frage(n): „Wie halten Sie fest, dass aus erkannten Mängeln Maßnahmen entstehen und nachverfolgt werden?"
- Optionen (fragenspezifisch):
   • Maßnahmenplan mit Verantwortlichem + Frist + Erledigungskontrolle → signal: stark · aktion: nachweis:Maßnahmenplan in Mappe
   • Maßnahmen werden notiert, aber Umsetzung nicht systematisch kontrolliert → signal: teil · aktion: dokument:massnahmen_evaluierungsbogen + prozess:Follow-up-Termin setzen
   • Mängel werden besprochen, aber nicht schriftlich nachverfolgt → signal: offen · aktion: dokument:massnahmen_evaluierungsbogen
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:massnahmen_evaluierungsbogen + Kurzanleitung PDCA
- Vernetzung: auto-befüllbar aus erzeugtem `massnahmen_evaluierungsbogen` (heute Alt-Code QB5.1.3/QB5.1.4 im `item_template_map` → **Re-Mapping: zusammenführen auf QB5.1.3**); **gekoppelt an QB5.1.2** (Audit liefert die Mängel) und **QB5.6.3** (CIRS-Meldung → Maßnahme); Ereignislog (Beschwerde/Sturz/CIRS) kann Maßnahmen automatisch auslösen. Leistungs-Relevanz: keine.
- Fachlicher Check: Der PDCA-/Maßnahmen-Regelkreis ist QPR-Kerngedanke „gelebtes QM" (nicht nur Mängel erkennen, sondern abstellen + kontrollieren). Anker korrekt: *schriftliche Nachverfolgbarkeit* (Verantwortlich/Frist/Status). Keine Caveats.
- Fehlende Vorlage? Nein — `massnahmen_evaluierungsbogen` existiert.

---

## Aspekt QB5.2 — Personalqualifikation und Fortbildung

### QB5.2.1 — Qualifikationen dokumentiert + regelmäßig überprüft
- Amtlich heute: „Werden die Qualifikationen aller Mitarbeitenden dokumentiert und regelmäßig überprüft?" (binaer)
- NEU – objektive Frage(n): „Wo sind die Qualifikationen Ihrer Mitarbeitenden hinterlegt?" (System leitet Vollständigkeit aus dem Mitarbeiterstamm ab — kein Selbsturteil)
- Optionen (fragenspezifisch):
   • Vollständig im Mitarbeiterstamm/Personalakte mit Nachweisen → signal: stark · aktion: nachweis:Qualifikationsübersicht (auto aus Stamm)
   • Im System erfasst, aber bei einzelnen MA fehlen Nachweise/Angaben → signal: teil · aktion: dokument:qualifikationsmatrix + prozess:Fehlende Nachweise je MA ergänzen
   • Nur auf Papier/verstreut, nicht zentral → signal: offen · aktion: dokument:qualifikationsmatrix + prozess:Personalstamm befüllen
   • Noch nicht systematisch erfasst → signal: offen · aktion: dokument:qualifikationsmatrix + Kurzanleitung
- Vernetzung: **auto-befüllbar aus Mitarbeiterstamm** — `StaffMember.primary_qualification`/`functions`/Nachweise pro aktivem MA; das System rechnet Abdeckungsgrad (X von Y MA mit hinterlegter Qualifikation) und leitet das Signal ab. **stützt** QB5.3 (Leitung) + QB5.5.1 (qualifikationsgerechte Besetzung) + QB5.2.2 (Fortbildung baut auf Qualifikationsprofil auf). Heute kein eigener `staff_qualification_check` für dieses Item → **Architektur-Erweiterung empfohlen**: Funktion `_check_qualifikation_dokumentiert()` (Abdeckungsgrad-Check, analog `_check_betreuungskraefte`).
- Fachlicher Check: 1a = Pflegefachpersonen/Pflegehilfskräfte; 1b = Betreuungskräfte §53b (`qpr-fachgrundlagen.md` Z.55–56). „Regelmäßig überprüft" = z. B. bei Einstellung + bei Funktionswechsel; QPR prüft Personalakten-Vollständigkeit. Anker objektiv (Erfassungsort + Abdeckungsgrad). Caveat: DSGVO — Qualifikationsdaten sind Personaldaten; reine Verknüpfung (kein neuer Upload) unkritisch.
- 1a vs. 1b: identische Frage; 1b-Hilfetext referenziert §53b SGB XI explizit (YAML 1b Z.263).
- Fehlende Vorlage? Nein — `qualifikationsmatrix` existiert (`_INDIVIDUAL_TEMPLATES`).

### QB5.2.2 — Systematischer Fortbildungsplan (gesetzeskonform)
- Amtlich heute: „Gibt es einen systematischen Fortbildungsplan, der den gesetzlichen und fachlichen Anforderungen entspricht?" (binaer)
- NEU – objektive Frage(n):
  1. „In welcher Form planen Sie Fortbildungen für das laufende Jahr?"
  2. (Folge, auto aus Stamm) „Sind die jährlichen Pflichtfortbildungen berücksichtigt?"
- Optionen (fragenspezifisch):
   • Jahres-Fortbildungsplan, alle MA + Pflichtthemen erfasst → signal: stark · aktion: nachweis:Fortbildungsplan in Mappe
   • Plan vorhanden, aber nicht alle MA / Pflichtthemen abgedeckt → signal: teil · aktion: dokument:fortbildungsplan (vervollständigen) + prozess:Pflichtthemen ergänzen
   • Fortbildungen finden statt, aber ohne Jahresplan → signal: offen · aktion: dokument:fortbildungsplan
   • Noch kein Fortbildungsplan → signal: offen · aktion: dokument:fortbildungsplan + Kurzanleitung
- Vernetzung: **auto-befüllbar aus Mitarbeiterstamm** (Liste aller aktiven MA = Soll-Teilnehmer; `weiterbildung_ue` zeigt Erfüllung); **gekoppelt an QB5.2.3** (Plan → Nachweise) + **QB5.4.2** (Hygieneschulung ist Pflicht-Bestandteil) + Fortbildungs-Intervalle erzeugen **„laufend zu erledigen"-Aufgaben** (Konzept §6a: Personalstamm-Intervalle → To-dos). **stützt** QB5.3 (Leitung) via Leitungs-Pflichtfortbildung.
- Fachlicher Check: **1b zwingend**: §53b-Betreuungskräfte brauchen **jährlich ≥ 16 UE Pflichtfortbildung** (GKV-Richtlinie §53b, Web-Recherche bestätigt) — das ist ein harter, prüfbarer Anker und sollte als Folge-Check erscheinen. 1a: Pflichtfortbildungen (Hygiene jährlich, Brandschutz, Datenschutz, ggf. BtM/Behandlungspflege) je nach Leistungsspektrum. „Gesetzlich/fachlich entspricht" wird so von normativem Urteil zu **prüfbarer Themen-/Teilnehmer-Abdeckung**. Caveat: Pflichtthemen-Katalog ist leistungsabhängig (→ aus Org-Leistungen ableitbar).
- 1a vs. 1b: 1b = §53b 16-UE-Regel als Folge-Check; 1a = pflegefachliche Pflichtthemen.
- Fehlende Vorlage? Nein — `fortbildungsplan` existiert (`_INDIVIDUAL_TEMPLATES`).

### QB5.2.3 — Fortbildungsnachweise gesammelt + prüfungsbereit
- Amtlich heute: „Werden Fortbildungsnachweise gesammelt und für Prüfungen bereitgehalten?" (binaer)
- NEU – objektive Frage(n): „Wie sammeln Sie die Teilnahmenachweise zu Fortbildungen?"
- Optionen (fragenspezifisch):
   • Zentrales Register/Mappe, je MA zuordenbar, aktuell → signal: stark · aktion: nachweis:Fortbildungsregister in Mappe
   • Nachweise vorhanden, aber unvollständig/nicht zentral → signal: teil · aktion: dokument:fortbildungsnachweis_register + prozess:Lücken je MA nachtragen
   • Nur einzelne Zertifikate, kein Register → signal: offen · aktion: dokument:fortbildungsnachweis_register
   • Noch keine Sammlung → signal: offen · aktion: dokument:fortbildungsnachweis_register + Kurzanleitung
- Vernetzung: **auto-befüllbar aus Mitarbeiterstamm** (Soll = aktive MA × Pflichtfortbildungen aus QB5.2.2; Ist = hinterlegte Nachweise) → Abdeckungs-Quote treibt Signal; **direkt gekoppelt an QB5.2.2** (Plan ist Soll, Register ist Ist — eine Antwort füllt die andere mit); **stützt QB5.4.2** (Hygieneschulung-Nachweis ist Teilmenge).
- Fachlicher Check: QPR kontrolliert Fortbildungsnachweise gezielt; fehlende Nachweise → Beanstandung (Web-Recherche, dmaonline). Anker objektiv (Sammelort + Zuordenbarkeit + Aktualität). Keine Caveats.
- Fehlende Vorlage? Nein — `fortbildungsnachweis_register` existiert (Beleg `document_generator.py:611`, description nennt „QB5.2.3").

### QB5.2.4 — Strukturierte Einarbeitung neuer Mitarbeitender
- Amtlich heute: „Werden neue Mitarbeitende strukturiert eingearbeitet?" (binaer)
- NEU – objektive Frage(n): „Wie läuft die Einarbeitung neuer Mitarbeitender ab?"
- Optionen (fragenspezifisch):
   • Einarbeitungskonzept mit Inhalten + Zeitplan + Mentor/Checkliste → signal: stark · aktion: nachweis:Einarbeitungskonzept in Mappe
   • Konzept vorhanden, aber ohne Checkliste/Mentoring-Nachweis → signal: teil · aktion: dokument:einarbeitungskonzept (ergänzen) + prozess:Einarbeitungs-Checkliste je Neueinstellung
   • Einarbeitung erfolgt informell „on the job" → signal: offen · aktion: dokument:einarbeitungskonzept
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:einarbeitungskonzept + Kurzanleitung
- Vernetzung: auto-befüllbar aus erzeugtem `einarbeitungskonzept` (heute Alt-Code QB5.1.5 im `item_template_map` → **Re-Mapping: QB5.2.4**); Mitarbeiterstamm liefert „neue MA" (`employment_date` jung) → erzeugt anlassbezogene To-do „Einarbeitung dokumentieren"; **stützt QB5.5.1** (qualifikationsgerechte Besetzung setzt Einarbeitung voraus).
- Fachlicher Check: QPR/MD erwartet definiertes Einarbeitungskonzept (Inhalte + Zeitplan); 1b betreuungsspezifisch. Anker objektiv (Konzept + Checkliste + Mentoring-Nachweis). Keine Caveats.
- Fehlende Vorlage? Nein — `einarbeitungskonzept` existiert (`_INDIVIDUAL_TEMPLATES`).

---

## Aspekt QB5.3 — Verantwortliche Pflegefachperson (1a) / Verantwortliche Betreuungsleitung (1b)

> **Höchste Vernetzungsdichte**: `staff_qualification_check.py` prüft diesen Aspekt heute schon automatisch (1a: QB5.3.1/.2/.3 vorhanden — der vierte Check `.3.6` Fachkraftquote gehört fachlich zu **QB5.5.1**). Alle drei Items hier sollen **primär aus dem Mitarbeiterstamm beantwortet werden**; die Frage an den Nutzer entfällt weitgehend, wenn die Leitung im Stamm korrekt hinterlegt ist (Konzept §6a).

### QB5.3.1 — Verantwortliche Leitung benannt + Qualifikation nachgewiesen
- Amtlich heute: 1a „Ist eine verantwortliche Pflegefachperson gemäß §71 SGB XI benannt und deren Qualifikation nachgewiesen?" / 1b „…verantwortliche Betreuungsleitung gemäß §71 Abs.1a SGB XI…" (binaer)
- NEU – objektive Frage(n): „Wer ist Ihre verantwortliche Leitung — und liegen die Qualifikationsnachweise vor?" (System prüft gegen Mitarbeiterstamm, kein Selbsturteil)
- Optionen (fragenspezifisch):
   • Leitung im Stamm hinterlegt, Qualifikation + Weiterbildung erfüllt → signal: stark · aktion: nachweis:Bestellungsurkunde + Qualifikationsnachweis in Mappe
   • Leitung hinterlegt, aber Angaben unvollständig (Weiterbildung-UE/Berufsjahre/Nachweis fehlt) → signal: teil · aktion: dokument:stellenbeschreibung + prozess:Mitarbeiterprofil/Nachweise ergänzen
   • Leitung tätig, aber nicht im System erfasst → signal: offen · aktion: prozess:Leitung im Mitarbeiterstamm anlegen + dokument:qualifikationsmatrix
   • Keine verantwortliche Leitung benannt → signal: offen · aktion: prozess:Leitung benennen + dokument:stellenbeschreibung + dokument:organigramm
- Vernetzung: **vollautomatisch aus Mitarbeiterstamm** — `staff_qualification_check.check_for_item("QB5.3.1", …)` → `_check_leitung_qualifikation()` prüft Funktion `leitung` + `primary_qualification` + `weiterbildung_ue ≥ 460` + `≥ 2 Jahre` (`employment_date`). Liefert ok/warnung/fehlt direkt als Signal-Quelle. **Re-Mapping: Code-Item QB5.3.1 == YAML QB5.3.1 (passt 1a!).** 1b: heute QB3.3.1 → **Re-Mapping auf QB5.3.1**. Stammdaten (Org-Leitung) speist Doku-Köpfe. **stützt QB5.3.2/.3** (dieselbe Person) + QB5.1.1 (Leitung verantwortet QM).
- Fachlicher Check: §71 Abs.3 SGB XI: Weiterbildung **≥ 460 Std** + **2 Jahre** hauptberufliche Tätigkeit **innerhalb der letzten 8 Jahre** (Rahmenfrist) — Web-Recherche bestätigt (sozialgesetzbuch-sgb.de). **Caveat/Befund:** `staff_qualification_check._years_since(employment_date)` prüft Betriebszugehörigkeit, NICHT die **8-Jahres-Rahmenfrist der einschlägigen Berufserfahrung** — fachlich nicht deckungsgleich. → **Experten-Review + Architektur:** ggf. separates Feld „einschlägige Berufsjahre/Rahmenfrist". 1b-Leitung: §71 Abs.1a — geringere fachliche Hürde (Betreuungsleitung, keine examinierte Pflegefachperson, `qpr-fachgrundlagen.md` Z.21/55), Schwellen ggf. anders → **prüfteil-spezifische Schwellen** statt 460-UE-Pflegelogik für 1b.
- 1a vs. 1b: 1a Pflegefachperson §71 (460 UE); 1b Betreuungsleitung §71 Abs.1a/§53b — eigener Schwellensatz nötig (heute prüft `_CHECKABLE_1B[QB3.3.1]` dieselbe 460-UE-Logik → fachlich für 1b zu hart, Review).
- Fehlende Vorlage? Nein — `stellenbeschreibung`, `qualifikationsmatrix`, `organigramm` existieren.

### QB5.3.2 — Leitung tatsächlich fachlich leitend tätig
- Amtlich heute: 1a/1b „Ist die verantwortliche [Pflegefachperson/Betreuungsleitung] tatsächlich fachlich leitend tätig?" (binaer)
- NEU – objektive Frage(n): „Woran lässt sich die fachliche Leitungstätigkeit im Alltag belegen?"
- Optionen (fragenspezifisch):
   • Leitung im Dienstplan mit Leitungsanteil + dokumentierte Steuerung (Visiten/Fallbespr./Freigaben) → signal: stark · aktion: nachweis:Dienstplan + Leitungsnachweis in Mappe
   • Leitung benannt + im Dienstplan, aber Leitungstätigkeit nicht dokumentiert → signal: teil · aktion: dokument:stellenbeschreibung (Aufgaben fixieren) + prozess:Leitungsaufgaben dokumentieren
   • Leitung überwiegend in Tätigkeiten ohne Leitungsfunktion → signal: offen · aktion: dokument:dienst_tourenplan (Leitungsanteil ausweisen) + prozess:Leitungszeit einplanen
   • Leitung faktisch nicht aktiv leitend → signal: offen · aktion: prozess:Leitungsfunktion klären + dokument:stellenbeschreibung
- Vernetzung: **auto-gestützt aus Mitarbeiterstamm** — heute `check_for_item("QB5.3.2")` → `_check_leitung_exists()` (Existenz). **Vorschlag-Erweiterung:** Dienstplan-Verknüpfung (Leitungsanteil) als stärkerer Beleg; gekoppelt an QB5.5.1 (Dienstplan). **stützt QB5.3.3** (Vertretung).
- Fachlicher Check: QPR prüft tatsächliche Wahrnehmung der fachlichen Leitung (Fachgespräch + Dienstplan, evidence_hint „Dienstplan, Fachgespräch, Tourenplan"). „Tatsächlich leitend" wird objektiviert über *dokumentierte Leitungstätigkeit + Dienstplan-Anteil* statt ja/nein. Caveat: kein fixer Mindest-Leitungsanteil im Gesetz — Option erfasst Faktum, erzwingt keine Quote.
- Fehlende Vorlage? Nein — `stellenbeschreibung`, `dienst_tourenplan` existieren.

### QB5.3.3 — Vertretungsregelung geregelt + dokumentiert
- Amtlich heute: 1a/1b „Ist die Vertretungsregelung für die [verantwortliche Pflegefachperson/Betreuungsleitung] geregelt und dokumentiert?" (binaer)
- NEU – objektive Frage(n): „Wer vertritt die Leitung bei Abwesenheit — und ist das schriftlich geregelt?"
- Optionen (fragenspezifisch):
   • Qualifizierte Stellvertretung benannt + schriftliche Vertretungsregelung → signal: stark · aktion: nachweis:Vertretungsregelung in Mappe
   • Stellvertretung benannt, aber Regelung nicht schriftlich/aktuell → signal: teil · aktion: dokument:stellenbeschreibung (Vertretung) + dokument:organigramm
   • Vertretung nur informell „im Bedarfsfall" → signal: offen · aktion: dokument:organigramm + prozess:Vertretung schriftlich festlegen
   • Keine Vertretungsregelung → signal: offen · aktion: prozess:Stellvertretung benennen + dokument:stellenbeschreibung
- Vernetzung: **auto-gestützt aus Mitarbeiterstamm** — `check_for_item("QB5.3.3")` → `_check_stellv()` prüft Funktion `stellv_leitung` (1a). 1b heute QB3.3.4 (→ `_check_fachkraftquote`, **fachlich fragwürdige Zuordnung**, siehe Reconciliation). **Re-Mapping nötig.** Gekoppelt an QB5.5.2 (Dienstausfall/Engpass-Vertretung).
- Fachlicher Check: Abwesenheits-Vertretung der Leitung muss sichergestellt + qualifiziert sein. Anker objektiv (benannte Person + Schriftform). Caveat: Stellvertretung sollte ihrerseits §71-/§53b-qualifiziert sein → optionaler Folge-Check gegen Stamm.
- Fehlende Vorlage? Nein — `stellenbeschreibung`, `organigramm` existieren.

---

## Aspekt QB5.4 — Hygieneplan und Infektionsschutz

> Heute im `item_template_map` als **QB5.2.x** geführt (Alt-Taxonomie „QB5.2 = Hygiene"). **Re-Mapping auf QB5.4.x zwingend**, sonst greifen die Hygiene-Vorlagen am falschen Item. Leitlinien-Map: KRINKO heute an `QB5.2.2` → **Re-Mapping auf QB5.4.1**.

### QB5.4.1 — Aktueller, einrichtungsspezifischer Hygieneplan
- Amtlich heute: 1a/1b „Liegt ein aktueller, einrichtungsspezifischer Hygieneplan vor?" (binaer) — *deckt zugleich die Pohl-Reformulierung QB5.2.2 „KRINKO-konform" ab (Datum-Anker statt Ja/Nein, _wissensbasis Z.222/260)*
- NEU – objektive Frage(n):
  1. „Welchen Stand hat Ihr Hygieneplan?"
  2. (Folge) „Wann wurde er zuletzt anhand aktueller KRINKO-/RKI-Empfehlungen überprüft?" [Datum]
- Optionen (fragenspezifisch):
   • Einrichtungsspezifischer Plan, Prüfung/Aktualisierung < 12 Monate, unterschrieben → signal: stark · aktion: nachweis:Hygieneplan + Revisionsdatum in Mappe
   • Plan vorhanden, aber Aktualisierung > 12 Monate / nicht KRINKO-abgeglichen → signal: teil · aktion: dokument:hygieneplan (aktualisieren) + nachweis:KRINKO-Abgleich (Leitlinien-Bibliothek)
   • Nur Muster-/Rahmenplan, nicht auf den Dienst zugeschnitten → signal: offen · aktion: dokument:hygieneplan (individualisieren) + prozess:Einrichtungsbezug ergänzen
   • Noch kein Hygieneplan → signal: offen · aktion: dokument:hygieneplan + Kurzanleitung
- Vernetzung: **auto-befüllbar aus Leitlinien-Bibliothek** — `leitlinien_library._KRINKO` (Händehygiene 2016, Flächen 2022, MRSA 2014) wird an diesem Item angeboten; eine ausgewählte KRINKO-Empfehlung beantwortet die „KRINKO-konform?"-Frage und landet als Beleg in der Mappe (Konzept §6a Leitlinien-Bibliothek). Auto-befüllbar aus erzeugtem `hygieneplan`. **stützt QB5.4.2** (Schulungsinhalt) + QB5.4.3 (Kontrolle) + QB5.1.1 (Hygieneplan = Kapitel im QM-Handbuch).
- Fachlicher Check: **Befund/Korrektur zur Wissensbasis:** Pohl schlug „letzten 2 Jahre" vor (Z.222) — der **RKI-Rahmen-Hygieneplan für ambulante Pflege fordert jedoch jährliche Aktualitätsprüfung** + **mindestens jährliche, dokumentierte Hygienebelehrung** (Web-Recherche, verbraucherschutz.sachsen-anhalt.de Rahmen-Hygieneplan). → **Intervall auf 12 Monate setzen, nicht 24.** Hygieneplan muss „jederzeit zugänglich" sein + auf KRINKO-Empfehlungen (Händehygiene, Flächen, Schutzkleidung) basieren. **Experten-Review:** 12 vs. 24 Monate final fixieren (Plan empfiehlt 12).
- 1a vs. 1b: identisch; 1b „ambulanter Betreuungsbereich" statt „Pflegebereich" (YAML 1b Z.297). KRINKO gilt für beide.
- Fehlende Vorlage? Nein — `hygieneplan` existiert (`_INDIVIDUAL_TEMPLATES`); ergänzend `desinfektionsplan` für Detailtiefe.

### QB5.4.2 — Regelmäßige Hygiene-/Infektionsschutz-Schulung
- Amtlich heute: 1a/1b „Werden Mitarbeitende regelmäßig zu Hygiene und Infektionsschutz geschult?" (binaer)
- NEU – objektive Frage(n): „Wann fand die letzte Hygieneschulung statt und wer hat teilgenommen?"
- Optionen (fragenspezifisch):
   • Jährliche Hygieneschulung, alle aktiven MA, dokumentiert → signal: stark · aktion: nachweis:Hygiene-Schulungsnachweis in Mappe
   • Schulung erfolgt, aber > 12 Monate her / nicht alle MA → signal: teil · aktion: dokument:fortbildungsplan (Hygiene terminieren) + dokument:fortbildungsnachweis_register
   • Hygiene nur bei Einarbeitung, keine Wiederholung → signal: offen · aktion: prozess:Jährliche Hygieneschulung planen + dokument:fortbildungsplan
   • Noch keine dokumentierte Hygieneschulung → signal: offen · aktion: dokument:fortbildungsplan + Kurzanleitung
- Vernetzung: **auto-befüllbar aus Mitarbeiterstamm** (Soll = aktive MA) **+ Fortbildungsregister** (QB5.2.3, Ist = Hygiene-Teilnahmen); **Teilmenge von QB5.2.2/5.2.3** (Hygieneschulung ist eine Pflichtfortbildung — eine Antwort füllt mehrere). Inhaltlicher Anker = Hygieneplan (QB5.4.1). Intervall-Logik erzeugt „jährlich fällig"-To-do.
- Fachlicher Check: **Mindestens jährliche, schriftlich dokumentierte Belehrung ist Pflicht** (RKI-Rahmen-Hygieneplan, Web-Recherche) — harter Anker, „regelmäßig" wird zu „jährlich + Teilnehmernachweis". Keine Caveats.
- Fehlende Vorlage? Nein — `fortbildungsplan` + `fortbildungsnachweis_register` decken es. Optionaler eigener `schulungsnachweis_hygiene` (niedrige Prio; Register reicht).

### QB5.4.3 — Einhaltung Hygienestandards kontrolliert + dokumentiert
- Amtlich heute: 1a/1b „Wird die Einhaltung von Hygienestandards regelmäßig kontrolliert und dokumentiert?" (binaer)
- NEU – objektive Frage(n): „Wie kontrollieren Sie, dass die Hygienestandards im Alltag eingehalten werden?"
- Optionen (fragenspezifisch):
   • Regelmäßige Hygienebegehung mit Protokoll + Maßnahmen → signal: stark · aktion: nachweis:Begehungsprotokoll in Mappe
   • Kontrollen erfolgen, aber unregelmäßig/ohne Protokoll → signal: teil · aktion: dokument:hygiene_begehungsprotokoll_1b *(1b)* / prozess:Begehungsprotokoll einführen *(1a)* + dokument:massnahmen_evaluierungsbogen
   • Nur anlassbezogen bei Auffälligkeiten → signal: offen · aktion: prozess:Begehungsturnus festlegen + dokument:hygieneplan (Kontrollverfahren)
   • Keine systematische Kontrolle → signal: offen · aktion: prozess:Hygienebegehung einführen + Kurzanleitung
- Vernetzung: auto-befüllbar aus erzeugtem `hygiene_begehungsprotokoll_1b` (existiert, 1b-spezifisch) bzw. Ereignislog (durchgeführte Begehungen); **gekoppelt an QB5.4.1** (Standard) + QB5.1.3 (Mängel→Maßnahmen) + QB5.1.2 (Begehung ist interne Audit-Form).
- Fachlicher Check: QPR erwartet nachvollziehbare Hygiene-Kontrolle (Begehung/Audit). Anker objektiv (Protokoll + Turnus + Maßnahmenableitung). **Befund:** Begehungsprotokoll-Template existiert nur als `hygiene_begehungsprotokoll_1b` — für **1a fehlt ein äquivalentes Template** (Reg-Eintrag nur 1b). → siehe Fehlende Vorlage.
- 1a vs. 1b: inhaltlich identisch; **Template-Lücke für 1a**.
- Fehlende Vorlage? **Ja — empfohlen**: `hygiene_begehungsprotokoll` (1a-Variante, oder bestehendes prüfteil-unabhängig schalten). Mittlere Priorität.

---

## Aspekt QB5.5 — Dienst- und Tourenplanung sowie Versorgungssicherheit

### QB5.5.1 — Kontinuierliche, qualifikationsgerechte Versorgung per Dienstplan
- Amtlich heute: 1a „…qualifikationsgerechte Versorgung aller betreuten Personen durch den Dienstplan sichergestellt?" / 1b „…Betreuung…" (binaer)
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass für jede Tour die passende Qualifikation eingeplant ist?"
- Optionen (fragenspezifisch):
   • Dienst-/Tourenplan mit Qualifikationszuordnung, Fachkräfte vorhanden → signal: stark · aktion: nachweis:Dienstplan + Qualifikationsübersicht in Mappe
   • Dienstplan vorhanden, Qualifikationszuordnung nicht systematisch → signal: teil · aktion: dokument:dienst_tourenplan + dokument:qualifikationsmatrix
   • Planung erfolgt, aber Engpässe bei Fachkraft-Abdeckung → signal: offen · aktion: dokument:qualifikationsmatrix + prozess:Fachkraft-Abdeckung sicherstellen
   • Keine qualifikationsbezogene Planung → signal: offen · aktion: dokument:dienst_tourenplan + Kurzanleitung
- Vernetzung: **auto-gestützt aus Mitarbeiterstamm** — heute `_check_fachkraftquote()` (im Code an QB5.3.6/QB3.3.4 gehängt → **Re-Mapping auf QB5.5.1**, wo es fachlich hingehört: „qualifikationsgerechte Besetzung"). Prüft, ob aktive Fachkräfte/Betreuungskräfte vorhanden. **stützt QB5.5.3** (Zeit) + nutzt QB5.2.1 (Qualifikationsprofil). Auto-befüllbar aus erzeugtem `dienst_tourenplan`.
- Fachlicher Check: 1a = Pflegefachpersonen-Einsatz (Behandlungspflege nur durch qualifizierte Kräfte); 1b = §53b-Betreuungskräfte. „Qualifikationsgerecht" wird objektiviert über *Qualifikationszuordnung im Plan + verfügbare Fachkräfte*. Caveat: Zuordnung Code-Check↔YAML-Item muss von Architektur sauber gezogen werden (heute Fehl-Zuordnung).
- 1a vs. 1b: 1a „Versorgung", 1b „Betreuung"; Personalbasis unterschiedlich.
- Fehlende Vorlage? Nein — `dienst_tourenplan`, `qualifikationsmatrix` existieren.

### QB5.5.2 — Dienstausfälle / Personalengpässe geregelt + dokumentiert
- Amtlich heute: 1a/1b „Werden Dienstausfälle und kurzfristige Personalengpässe geregelt und dokumentiert?" (binaer)
- NEU – objektive Frage(n): „Was passiert bei einem kurzfristigen Personalausfall — und ist das geregelt?"
- Optionen (fragenspezifisch):
   • Schriftliche Vertretungs-/Ausfallregelung + Notfallkontaktliste, Änderungen dokumentiert → signal: stark · aktion: nachweis:Vertretungsplan in Mappe
   • Regelung vorhanden, aber Ausfälle/Änderungen nicht dokumentiert → signal: teil · aktion: dokument:dienst_tourenplan (Änderungsprotokoll) + prozess:Ausfälle dokumentieren
   • Ausfälle werden ad hoc gelöst, ohne feste Regel → signal: offen · aktion: prozess:Ausfallregelung schriftlich + dokument:notfallplan
   • Keine Regelung → signal: offen · aktion: dokument:notfallplan + Kurzanleitung
- Vernetzung: gekoppelt an QB5.3.3 (Leitungs-Vertretung) + QB5.5.1 (Dienstplan); Mitarbeiterstamm liefert verfügbare Vertretungskräfte; Ereignislog (dokumentierte Ausfälle) als lebender Nachweis.
- Fachlicher Check: Versorgungssicherheit ist QPR-Kern (kein Versorgungsabbruch). Anker objektiv (Schriftform + Dokumentation realer Ausfälle). Keine Caveats.
- Fehlende Vorlage? Nein — `dienst_tourenplan`, `notfallplan` existieren (ggf. eigenständige `vertretungsregelung_ausfall`-Vorlage als Komfort, niedrige Prio).

### QB5.5.3 — Tourenplanung mit ausreichend Zeit für qualitätsgerechte Versorgung
- Amtlich heute: 1a „…ausreichend Zeit für qualitätsgerechte Versorgung…" / 1b „…Betreuung…" (binaer) — *adressiert Nowak/Aydin-Kritik „genügend Zeit?" subjektiv (_wissensbasis Z.261); Reformulierung über Stellenbeschreibung/Stundenregelung-Anker*
- NEU – objektive Frage(n): „Wie kalkulieren Sie die Zeit pro Einsatz/Tour?"
- Optionen (fragenspezifisch):
   • Tourenplan mit hinterlegten Einsatz-/Leistungszeiten + Zeiterfassung → signal: stark · aktion: nachweis:Tourenplan + Leistungsverzeichnis in Mappe
   • Zeiten kalkuliert, aber ohne Abgleich mit Ist-Zeiten → signal: teil · aktion: dokument:dienst_tourenplan + prozess:Soll/Ist-Zeiten abgleichen
   • Touren erfahrungsbasiert geplant, keine hinterlegten Zeiten → signal: offen · aktion: dokument:dienst_tourenplan + prozess:Leistungszeiten hinterlegen
   • Keine systematische Zeitkalkulation → signal: offen · aktion: dokument:dienst_tourenplan + Kurzanleitung
- Vernetzung: gekoppelt an QB5.5.1 (Plan) + Org-Leistungen (Leistungsverzeichnis → Soll-Zeiten); Mitarbeiterstamm (verfügbare Stunden); QB5.3.2 (Leitung verantwortet realistische Planung).
- Fachlicher Check: **Wichtiger Umbau-Punkt** — die alte Frage „genügend Zeit?" ist die Paradefrage für Selbsterwünschtheit (niemand sagt „zu wenig Zeit"). Reformulierung erfasst *wie* kalkuliert wird (objektiv), nicht *ob es reicht* (subjektiv). Wissensbasis-Vorschlag „Stellenbeschreibung/Stundenregelung Leitung" (Z.261) passt eher zu QB5.3, hier auf **Einsatz-Zeitkalkulation** zugeschnitten. Caveat: kein gesetzlicher Mindest-Zeitschlüssel im ambulanten Bereich → Faktum erfassen, nicht Quote erzwingen.
- 1a vs. 1b: 1a „Versorgung", 1b „Betreuung".
- Fehlende Vorlage? Nein — `dienst_tourenplan` existiert; Soll/Ist-Zeit ist eher Software-Feld als Vorlage.

---

## Aspekt QB5.6 — Beschwerde- und Risikomanagement sowie Datenschutz

### QB5.6.1 — Dokumentiertes, zugängliches Beschwerdemanagement
- Amtlich heute: 1a/1b „Gibt es ein dokumentiertes Beschwerdemanagementsystem, das für alle zugänglich ist?" (binaer)
- NEU – objektive Frage(n): „Wie können Klient:innen/Angehörige Beschwerden äußern — und wie werden sie erfasst?"
- Optionen (fragenspezifisch):
   • Schriftliches Verfahren + Beschwerdeformular/-register, für alle zugänglich → signal: stark · aktion: nachweis:Verfahrensanweisung Beschwerdemanagement in Mappe
   • Beschwerden werden erfasst, aber ohne festes Verfahren/Register → signal: teil · aktion: dokument:beschwerdeformular + dokument:verfahrensanweisung_sop (Beschwerdemanagement)
   • Beschwerden nur mündlich/ad hoc → signal: offen · aktion: dokument:beschwerdeformular + prozess:Verfahren + Aushang
   • Kein Beschwerdemanagement → signal: offen · aktion: dokument:beschwerdeformular + Kurzanleitung
- Vernetzung: auto-befüllbar aus erzeugtem `beschwerdeformular`; Ereignislog (erfasste Beschwerden) als lebender Nachweis → speist auch QB4.1.3 (1a Angehörigen-Kommunikation, im `item_template_map` bereits `beschwerdeformular`); **gekoppelt an QB5.6.2** (Bearbeitung) + QB5.1.3 (Beschwerde→Maßnahme). Stammdaten (Ansprechpartner) für Aushang.
- Fachlicher Check: Beschwerdemanagement ist QPR-Pflichtbestandteil (systematisch erfassen/bearbeiten/auswerten). Anker objektiv (Verfahren + Zugänglichkeit + Register). Keine Caveats.
- Fehlende Vorlage? Nein — `beschwerdeformular` existiert; ergänzend `verfahrensanweisung_sop` für das Verfahren. Optional dediziertes `beschwerderegister` (niedrige Prio).

### QB5.6.2 — Beschwerden zeitnah bearbeitet + Rückmeldung
- Amtlich heute: 1a/1b „Werden Beschwerden zeitnah bearbeitet und Rückmeldungen an Beschwerdeführer gegeben?" (binaer)
- NEU – objektive Frage(n): „Wie dokumentieren Sie Bearbeitung und Rückmeldung einer Beschwerde?"
- Optionen (fragenspezifisch):
   • Je Beschwerde: Eingang, Bearbeitung, Rückmeldung mit Datum dokumentiert → signal: stark · aktion: nachweis:Beschwerdebearbeitungsprotokoll in Mappe
   • Bearbeitung dokumentiert, Rückmeldung nicht systematisch → signal: teil · aktion: dokument:beschwerdeformular (Bearbeitungsteil) + prozess:Rückmeldung festhalten
   • Bearbeitung erfolgt, aber nicht nachvollziehbar dokumentiert → signal: offen · aktion: dokument:beschwerdeformular + prozess:Bearbeitungsfristen festlegen
   • Noch kein dokumentierter Bearbeitungsweg → signal: offen · aktion: dokument:beschwerdeformular + Kurzanleitung
- Vernetzung: **direkt gekoppelt an QB5.6.1** (ein Beschwerde-Datensatz trägt Eingang→Bearbeitung→Rückmeldung; eine Antwort füllt beide); Ereignislog (Beschwerdevorgänge mit Status) als Nachweis; QB5.1.3 (wiederkehrende Beschwerden → Maßnahme).
- Fachlicher Check: „Zeitnah" wird über *dokumentierte Bearbeitungs-/Rückmeldedaten* objektiviert (statt Selbsturteil „ja, zeitnah"). Anker objektiv. Keine Caveats.
- Fehlende Vorlage? Nein — `beschwerdeformular` deckt Eingang + Bearbeitung; ggf. um Bearbeitungs-/Rückmeldefelder erweitern (Template-Pflege, kein neues Template).

### QB5.6.3 — Kritische Ereignisse / Beinahe-Fehler systematisch erfasst (CIRS)
- Amtlich heute: 1a/1b „Werden kritische Ereignisse und Beinahe-Fehler systematisch erfasst und ausgewertet?" (binaer)
- NEU – objektive Frage(n): „Wie melden und besprechen Mitarbeitende kritische Ereignisse oder Beinahe-Fehler?"
- Optionen (fragenspezifisch):
   • CIRS/Fehlermeldesystem mit Meldebogen + regelmäßiger Auswertung → signal: stark · aktion: nachweis:CIRS-Auswertung in Mappe
   • Meldebogen vorhanden, aber keine systematische Auswertung → signal: teil · aktion: dokument:cirs_meldebogen + prozess:Auswertung im Team etablieren
   • Ereignisse werden besprochen, aber nicht erfasst → signal: offen · aktion: dokument:cirs_meldebogen + prozess:Meldekultur einführen
   • Kein Fehlermeldesystem → signal: offen · aktion: dokument:cirs_meldebogen + Kurzanleitung
- Vernetzung: auto-befüllbar aus erzeugtem `cirs_meldebogen` (existiert; Template referenziert selbst „QB5, Aspekt 5.1" — **Re-Mapping-Hinweis**); Ereignislog (Stürze/Beinahe-Fehler) als lebender Nachweis → starke Kopplung mit QB1 (Risiken) + QB5.1.3 (Meldung→Maßnahme); QB5.1.2 (Auswertung = QM-Aktivität).
- Fachlicher Check: CIRS ist als QM-Bestandteil im ambulanten Bereich erwartet (Fehlerkultur). „Systematisch erfasst + ausgewertet" = Meldebogen + Auswertungsrhythmus. Caveat: CIRS im ambulanten Kleinbetrieb oft schlank — niedrigschwellige Meldewege als `stark` anerkennen (nicht Krankenhaus-CIRS verlangen). Experten-Review: Mindestanforderung für Kleinstdienste.
- Fehlende Vorlage? Nein — `cirs_meldebogen` existiert (`document_generator.py:619`).

### QB5.6.4 — Datenschutzrechtliche Anforderungen eingehalten
- Amtlich heute: 1a „…im Umgang mit Patientendaten…" / 1b „…Klientendaten…" (binaer)
- NEU – objektive Frage(n): „Wie ist der Datenschutz in Ihrem Dienst geregelt?"
- Optionen (fragenspezifisch, Mehrfachauswahl):
   • Datenschutzkonzept + (falls erforderlich) benannte:r Datenschutzbeauftragte:r + Einwilligungen → signal: stark · aktion: nachweis:Datenschutzkonzept in Mappe
   • Einzelne Bausteine vorhanden (z. B. Einwilligungen), aber kein Gesamtkonzept → signal: teil · aktion: dokument:datenschutzkonzept + dokument:einwilligungsdokument
   • Datenschutz informell gelebt, nichts schriftlich → signal: offen · aktion: dokument:datenschutzkonzept + prozess:Verarbeitungsverzeichnis anlegen
   • Noch nicht geregelt → signal: offen · aktion: dokument:datenschutzkonzept + Kurzanleitung
- Vernetzung: auto-befüllbar aus erzeugtem `datenschutzkonzept` (`_INDIVIDUAL_TEMPLATES`); gekoppelt an QB1.1.4 (Einwilligung/Schweigepflichtentbindung, `einwilligungsdokument`) — eine vorhandene Einwilligungspraxis stützt dieses Item; Org-Stammdaten (DSB-Benennung) speist Konzept-Kopf. **Querverweis Projekt-Memory:** DSGVO-Pre-Launch-Blocker (AVV, Verschlüsselung, Löschkonzept) — dieses Item spiegelt teils dieselben Pflichten; Konsistenz mit Produkt-AVV wahren.
- Fachlicher Check: DSGVO + ggf. DSB-Pflicht (abhängig von MA-Zahl/Verarbeitungsart). „Eingehalten" wird über *vorhandene Bausteine* objektiviert. Caveat: DSB-Pflicht ist bedingt (nicht jeder Kleinstdienst braucht benannten DSB) → Option „falls erforderlich". Keine Rechtsberatung im Tool — Hinweis-Charakter.
- 1a vs. 1b: nur Wording „Patienten-" vs. „Klientendaten".
- Fehlende Vorlage? Nein — `datenschutzkonzept` + `einwilligungsdokument` existieren.

---

## Zusammenfassung

**Anzahl Items:** 20 amtliche QB5-Items je Prüfteil (1a = 1b strukturgleich; 6 Aspekte QB5.1–QB5.6). Alle heute `binaer` → alle auf objektive, nachweis-/datum-verankerte Frage-Optionen umgestellt; **keine ja/nein-Frage bleibt**, keine „Versager"-Option.

**1a vs. 1b:** Strukturell identisch. Differenzen ausschließlich in den **rechtlich-personellen Ankern**: QB5.2/5.3/5.5 — 1a Pflegefachperson §71 (460 UE, 2 J. in 8-J.-Rahmenfrist) + Pflegehilfskräfte; 1b Betreuungsleitung §71 Abs.1a + Betreuungskräfte §53b (160 UE Grundqualifikation + **16 UE/Jahr Pflichtfortbildung**). QM/Hygiene/Beschwerde/Datenschutz wortgleich (1b nur „Betreuung/Klient" statt „Versorgung/Patient").

**Neue Vorlagen nötig (Priorität):**
1. **`hygiene_begehungsprotokoll` für 1a** (heute nur 1b-Variante existiert) — QB5.4.3, mittlere Prio.
2. **`auditprotokoll_interne_begehung` / `qualitaetszirkel_protokoll`** — QB5.1.2, niedrige Prio (SOP-Näherung trägt).
3. Optional/Komfort: `beschwerderegister`, `vertretungsregelung_ausfall`, `schulungsnachweis_hygiene` — niedrige Prio, bestehende Templates decken ab.
→ **Abdeckung ist sehr hoch:** 17 von 20 Items haben ein passendes Template; nur QB5.4.3 (1a) hat eine echte Lücke.

**Größte fachliche Risiken / Experten-Review-Punkte:**
1. **Item-Code-Reconciliation (BLOCKER):** YAML-Taxonomie (QB5.1–5.6, 20 Items) ≠ Code-Maps (`item_template_map`, `staff_qualification_check`, `leitlinien_library` führen QB5.2=Hygiene, QB5.3.6, 1b unter QB3). Ohne Re-Mapping greifen Auto-Befüllung, Leitlinien- und Template-Kopplung in QB5 ins Leere. → Architektur-/Migrations-Aufgabe, vor Inhalts-Rollout.
2. **Leitungs-Qualifikationscheck §71 (1a):** `staff_qualification_check._years_since(employment_date)` misst Betriebszugehörigkeit, nicht die einschlägige Berufserfahrung in 8-Jahres-Rahmenfrist → fachlich nicht deckungsgleich. Für **1b** ist die 460-UE-Pflegelogik fachlich zu hart (Betreuungsleitung ≠ examinierte Pflegefachperson) → prüfteil-spezifische Schwellen.
3. **Hygieneplan-Intervall:** Plan setzt **12 Monate** (RKI-Rahmen-Hygieneplan: jährliche Aktualitätsprüfung + jährliche dokumentierte Belehrung) — korrigiert den Wissensbasis-Vorschlag „2 Jahre" (Pohl). Final fixieren.
4. **CIRS-Mindestanforderung Kleinstdienste:** niedrigschwellige Meldewege als `stark` anerkennen, kein Krankenhaus-CIRS verlangen.
5. **Fachgespräch-Gleichrang:** QPR-2026 wertet das Fachgespräch gleichrangig zur Dokumentenprüfung — vorhandene Dokumente allein erzeugen `stark` nur, wenn das Verfahren auch *gelebt* wird; das Tool kann nur die Dokumenten-/Datenseite belegen (Grenze transparent kommunizieren).

## HEART-/Mehrwert-Hypothese

QB5 ist der Bereich mit der **stärksten ja/nein-Verzerrung** (drei Tester belegen „alle kreuzen ja") und **zugleich der höchsten Vernetzungsdichte** — damit der größte Hebel des ganzen Redesigns.

- **Happiness:** Statt „Gibt es einen Hygieneplan? [ja/nein]" (Schuldfrage) fragt das System „Welchen Stand hat Ihr Hygieneplan?" und bietet bei jeder Lücke sofort die fertige Vorlage + KRINKO-Quelle. Aus 20 Verhör-Fragen werden 20 lösbare Aufgaben mit Ein-Klick-Dokument.
- **Engagement / wachsender Wert:** QB5.2/5.3/5.5 beantworten sich **fast von selbst aus dem Mitarbeiterstamm** (Leitung benannt, UE, Fachkräfte) — der Nutzer pflegt Personal *einmal* und sieht acht Items grün werden. Das belohnt Datenpflege sichtbar.
- **Adoption / Task success:** Die Kopplung QM-Handbuch (5.1.1) ↔ alle Einzel-VAs schließt den Kreis: jede in QB5 erzeugte Vorlage füllt das Handbuch und belegt mehrere Items gleichzeitig — „Realität einmal erfassen → prüfungsfertige QM-Welt".
- **Ehrlichere Daten:** Datum-/Beleg-Anker (Revisionsdatum, letzte Schulung, Maßnahmen-Status) statt Selbstnote liefern dem MD-Prep *belastbare* Bereitschaft statt Schönfärbung — und decken reale Lücken auf, die das alte ja/nein systematisch verbarg.
