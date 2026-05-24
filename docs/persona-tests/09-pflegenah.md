# Persona-Test 09 — Jens Kowalski, PflegeNah

**Durchgeführt:** 2026-05-24  
**URL:** https://qpr.froehlichdienste.de  
**Prüfteil:** 1a (ambulant)  
**Org:** PflegeNah (~22 MA)  
**Assessment-ID:** 17  

---

## Persona & Problem

Jens Kowalski, 55, Inhaber eines ambulanten Pflegedienstes mit ~22 Mitarbeitenden. Er hat gerade eine MD-Prüfung hinter sich, die mit einer C-Bewertung in zwei konkret beschreibbaren Bereichen endete:

1. **Maßnahmen werden nicht evaluiert** (QB5.1.4) — das QM-System läuft, aber die Wirksamkeitsprüfung wird nicht dokumentiert.
2. **Beratung nicht dokumentiert** (QB1.2.3, QB2.4.3, QB2.9.5, QB2.10.5, QB3.3.5) — Beratungsleistungen finden statt, hinterlassen aber keine prüffesten Spuren in der Akte.

Folgeprüfung erwartet. Jens' Druck: Er braucht *jetzt* belastbare Nachweisdokumente für genau diese Lücken, keine theoretischen Empfehlungen.

**Bewertung der Problemschärfe:** Beide Schwachstellen sind prüfungsrelevant und in der aktuellen QPR-2026-Systematik klar verortet. Die Persona passt gut zum Produktversprechen.

---

## Onboarding

**Ablauf:** POST /api/org/onboard — HTTP 201, Antwort in < 1 Sekunde.

- Alle Pflichtfelder (org_name, pruefteil, email, password, first_name, last_name) wurden akzeptiert.
- Org-ID 29, User-ID 30 wurden korrekt angelegt.
- Kein E-Mail-Bestätigungsschritt, kein Captcha — direkter Einstieg, was für Testzwecke gut, für Produktion aber ein Sicherheitshinweis ist.
- Kein IK-Nummern-Feld beim Onboarding — in den generierten Dokumenten erscheint „IK: —", was einen Nachpflegschritt im Org-Profil erfordert.

**Urteil:** Reibungslos und schnell. Für jemanden mit Zeitdruck angenehm — kein langer Wizard.  
**Minuspunkt:** Fehlendes IK-Nummern-Feld beim Onboarding, das sich in leere Felder in allen PDFs niederschlägt.

---

## Readiness-Check (Treffsicherheit Schwachstellen)

### Befund

- Katalog 2026.2, 84 Items über 21 Aspekte (QB1–QB5).
- 78 ABCD/binaer-Items beantwortet, 6 QB4-Freitextitems offen gelassen.
- Gesetzt: C-Bewertungen auf QB1.2.3, QB2.4.3, QB2.9.5, QB2.10.5, QB3.3.5 (Beratungsthemen) sowie QB5.1.4 (Evaluierung).

### Gaps-Auswertung (GET /api/readiness/assessments/17/gaps)

Die API liefert 12 Lücken, davon 6 aus der gezielten C-Eingabe:

| QB | Code | Problem |
|----|------|---------|
| QB1 | QB1.2.3 | Beratung/Hinweis auf Risiken nicht dokumentiert |
| QB2 | QB2.4.3 | Beratung An- und Zugehörige bei Verhaltensauffälligkeiten |
| QB2 | QB2.9.5 | Beratung durch Pflegefachperson (Qualifikationsnachweis fehlt) |
| QB2 | QB2.10.5 | Beratung Selbstpflegekompetenz durch Fachkraft |
| QB3 | QB3.3.5 | Anleitung/Beratung An- und Zugehörige bei pHKP |
| QB5 | QB5.1.4 | Maßnahmen werden nicht evaluiert |

Zusätzlich: 6 QB4-Items (Freitext) als "offen" markiert — korrekt, weil nicht ausgefüllt.

### Kritische Analyse

**Positiv:**
- Alle eingegebenen C-Schwachstellen erscheinen in der Lückenliste mit korrekter Zuordnung zu QB-Code, Aspekt und Evidence-Hinweis.
- Evidence-Hinweise sind praxistauglich: „Qualifikationsnachweis; Befragung" (QB2.9.5) oder „QM-Dokumente; Fachgespräch" (QB5.1.4) — das ist das, was der MD wirklich prüft.
- Die Lückenliste ist QB-geordnet und enthält genaue Item-Codes — für Jens direkt nutzbar.

**Negativ:**
- **Score-Anzeige verwirrend:** QB1 zeigt `score: 1.0` (= 100% Beantwortungsquote) und `ampel: rot` (= C vorhanden). Die Semantik von "Score" ist hier Fertigstellungsgrad, nicht Qualität — das wird nirgends erklärt. Ein Nutzer ohne technisches Verständnis könnte `score: 1.0` als "alles super" lesen.
- **Keine Priorisierung innerhalb der Lücken:** C und D werden nicht nach Schwere sortiert. QB2 hat 3 C-Items, QB1 nur eines — aber der Report gibt keine "hier anfangen"-Empfehlung.
- **QB4 (Freitext) erzeugt 6 "offen"-Lücken** in der Gaps-Liste, obwohl das kein Fehler ist, sondern ein anderer Itemtyp. Das wirkt gegenüber Jens nach innen wie offene Hausaufgaben, die er nicht versteht.
- **Keine Hinweise auf Folgeprüfung/Zeitdruck:** Das System weiß nicht, dass Jens unter Druck steht. Es gibt kein "Prioritätslevel basierend auf letzter Prüfung".

**Treffsicherheit:** 6 von 6 eingegebenen Schwachstellen korrekt identifiziert. Die Gaps-Liste ist vollständig.

---

## Dokumente (lösen sie das C-Problem?)

### Dokument 1: Maßnahmenevaluierungsbogen (template: `massnahmen_evaluierungsbogen`, QB5)

**Generiert für:** QB5.1.4 (`answer_id: 471`)  
**Dateigröße:** ~38 KB, 4 Seiten

**Inhalt:**
- Seite 1: Dokumentenlenkung (Org-Name, IK-Feld leer, Erstelldatum, Status "Entwurf")
- Seite 2: PDCA-Tabelle mit 8 Zeilen: Quelle (Audit/Beschwerde/CIRS/Fallbesprechung/MD-Prüfung), Maßnahme, Verantwortlich, Umsetzung-bis, Evaluation-am, Ergebnis (gewirkt/neue Maßnahme)
- Seite 3: Bestätigung, Revisionsdatum, Mitgeltende Unterlagen (QB5.1.3/5.1.4, § 113 SGB XI)
- Seite 4: Änderungshistorie

**Prüfungsfestigkeit:**
- Das PDCA-Schema (Quelle → Maßnahme → Wirksamkeit) ist exakt die Struktur, die QB5.1.4 verlangt.
- Die "Quelle: MD-Prüfung" Checkbox ist ausdrücklich vorhanden — Jens kann die laufende Prüfsituation direkt eintragen.
- Rechtsgrundlage (§ 113 SGB XI) korrekt angegeben.
- **KEIN vorausgefüllter Inhalt** — das Formular ist komplett leer außer Org-Name. Der MD sieht beim nächsten Besuch also: ausgefülltes PflegeNah-Formular mit Datum, wenn Jens es führt. Das ist grundsätzlich in Ordnung.

**Kritik:**
- Das Dokument ist ein generisches PDCA-Blankoformular. Es enthält **keinen vorausgefüllten Musterbeleg** für die QPR-Situation (z. B. "C-Befund Maßnahmenevaluierung → Maßnahme: Einführung monatliches QM-Protokoll → Evaluation: …"). Jens muss die Entlastungsarbeit selbst leisten.
- Kein Hinweis, was ein "vollständig ausgefüllter" Evaluierungsbogen bei der MD-Prüfung konkret nachweist.
- Keine Verbindung zum Assessment (Assessment-ID nicht im Dokument verankert).

**Kann es die C-Bewertung verhindern?** Ja — aber nur wenn Jens das Formular tatsächlich befüllt und bei der Folgeprüfung vorlegt. Das Dokument ist das richtige Werkzeug, aber keine automatische Lösung. Für einen 55-jährigen Inhaber ohne QM-Expertise wäre ein ausgefülltes Beispiel ("wie füllt man das aus?") sehr hilfreich.

---

### Dokument 2: Beratungs- und Hinweisprotokoll Risiken (template: `beratungsprotokoll_risiken`, QB1)

**Generiert für:** QB1.2.3 (`answer_id: 407`)  
**Dateigröße:** ~33 KB, 3 Seiten

**Inhalt:**
- Seite 1: Dokumentenlenkung, Zweck ("belegt Beratung zu Risiken, auch bei abgelehnter Empfehlung")
- Seite 2: Protokolltabelle (Datum, erkanntes Risiko, Beratungsinhalt, durch wen, angenommen/abgelehnt, Handzeichen)
- Seite 3: Mitgeltende Unterlagen (QB1/QB2, § 11 SGB XI)

**Prüfungsfestigkeit:**
- Die Checkbox "angenommen / abgelehnt" ist ein wichtiger Rechtsdokumentationsaspekt — das ist korrekt und sicherheitsrelevant.
- Die Zweckbeschreibung ("sichert die Bewertung auch bei abgelehnter Empfehlung") zeigt gutes Verständnis der MD-Prüflogik.
- Spalte "Beratungsinhalt" ist frei — kein Beispiel, was da hineingehört.

**Kritik:**
- Das Protokoll deckt QB1.2.3, QB2, QB3.3.5 ab — aber die **Beratungsqualifikation** (QB2.9.5: Beratung durch Pflegefachperson) lässt sich damit nicht nachweisen. Dafür fehlt ein Feld "Qualifikation der beratenden Person" im Protokoll.
- QB2.9.5 und QB2.10.5 ("Beratung durch Fachkraft") erfordern eigentlich einen Qualifikationsnachweis, kein Protokoll. Das System bietet für QB2.9.5 den Anleitungsplan-Angehörige an — das ist verwandt, aber nicht direkt ein Qualifikationsnachweis.
- Kein vorgefülltes Beispiel-Risikoszenario.

**Kann es die C-Bewertung verhindern?** Ja für QB1.2.3, QB2.4.3, QB3.3.5. Für QB2.9.5/QB2.10.5 (Qualifikationsnachweis) reicht dieses Dokument allein nicht.

---

### Dokument 3: Anleitungsplan pflegende Angehörige (template: `anleitungsplan_angehoerige`, QB2)

**Generiert für:** QB2.9.5 (`answer_id: 442`)  
**Dateigröße:** ~33 KB, 3 Seiten

**Inhalt:**
- Anleitungsschritte mit Methode (erklärt/gezeigt/angeleitet), Kompetenzstand (beobachtet/unter Anleitung/selbstständig)
- Mitgeltende Unterlagen: QB2, § 45 SGB XI

**Prüfungsfestigkeit:**
- Gut strukturiert für QB2.9 (Kompetenzentwicklung Angehörige).
- Adressiert das Beratungs-/Anleitungsthema methodisch.
- **Aber:** QB2.9.5 fragt, ob die Beratung durch eine Pflegefachperson mit mind. dreijähriger Ausbildung erfolgt — das ist eine **Qualifikationsfrage**, kein Formularinhalt. Das Dokument zeigt nur, *dass* Anleitung stattfindet, nicht *von wem* mit welcher Qualifikation.

**Lücke:** Kein spezifisches Dokument zum Qualifikationsnachweis (Zertifikate, Ausbildungsnachweise, Stellenbeschreibung mit Qualifikationsanforderung). Das Template `qualifikationsmatrix` (QB5) wäre hier relevanter.

---

### Template-Mapping-Bewertung

| QB-Lücke | Empfohlenes Template | Treffer? |
|----------|---------------------|----------|
| QB5.1.4 Maßnahmen evaluiert | massnahmen_evaluierungsbogen | ✓ Richtig |
| QB1.2.3 Beratung Risiken | beratungsprotokoll_risiken | ✓ Richtig |
| QB2.4.3 Beratung Angehörige | beratungsprotokoll_risiken / anleitungsplan | ~ Teilweise |
| QB2.9.5 Beratung durch Pflegefachperson | anleitungsplan_angehoerige | ~ Indirekt — Qualifikationsnachweis fehlt |
| QB2.10.5 Beratung Selbstpflegekompetenz | anleitungsplan_patient | ~ Teilweise |
| QB3.3.5 Beratung pHKP | beratungsprotokoll_risiken / phkp_krisenplan | ~ Teilweise |

---

## Mappe & PDF-Qualität

**Mappe:** POST /api/documents/mappe.pdf → HTTP 200, 9 Seiten, 74 KB.

**Struktur:**
- Seite 1: Deckblatt (Einrichtungsname, Prüfteil, Datum)
- Seite 2: Checkliste offene Punkte (nach QB gegliedert, konkrete Nachweise aufgelistet)
- Seiten 3–9: Beratungsprotokoll + Maßnahmenevaluierungsbogen eingebunden

**Positiv:**
- Checkliste auf Seite 2 ist hochwertig: listet praxisnah auf, was der MD zusätzlich erwartet (Risikoassessments, Leistungsnachweise, Medikamentenplan usw.).
- Alle generierten Dokumente werden automatisch in die Mappe gebunden.
- Klarer Hinweis "ENTWURF — vor Einreichung prüfen".

**Kritisch:**
- QB2, QB3 zeigen "Noch keine Dokumente vorhanden" — obwohl Jens C-Items in QB2 hat und ein Anleitungsplan generiert wurde. Der Anleitungsplan taucht in der Mappe nicht auf (wurde nach der ersten Mappe generiert? Oder Mapping-Lücke). Das suggeriert, die Mappe sei unvollständig.
- Die Mappe hat **keinen Verweis auf das Assessment** (ID, Datum, Durchführender).
- Leere IK-Nummer auf Deckblatt sieht unprofessionell aus.

**PDF-Rendering-Artefakte:**
- Beim pdfplumber-Extrakt erscheinen einzelne Buchstaben `F`, `R`, `U`, `W`, `T`, `N`, `E` als isolierte Zeichen zwischen Tabellenzeilen. Das ist ein PDF-Layering/Rendering-Artefakt beim Textextraktion, visuell im Reader wahrscheinlich nicht sichtbar — sollte aber geprüft werden. Möglicherweise ein "ENTWURF"-Wasserzeichen, das als Textschicht im PDF liegt und beim Export zerstreut wird.

---

## Zufriedenheit & Zahlungsbereitschaft

**Als Jens Kowalski bewertet:**

*Was gut funktioniert:*
- Onboarding in 30 Sekunden, kein Bürokratie-Overhead.
- Der Self-Check findet meine echten Schwächen — keine generischen Checklisten.
- Für QB5.1.4 gibt es sofort das richtige Formular. Das hätte meine PDL sonst selbst erstellen müssen.
- Der Readiness-Report ist ein gutes Briefing-Dokument für mein Team.

*Was mich stört:*
- Die Dokumente sind leer — ich muss sie trotzdem selbst ausfüllen. Ich habe das Gefühl, ich bekomme ein Word-Template für 80€, das ich genauso bei Google finden könnte.
- „Score: 1.0" sieht gut aus, aber die Ampel ist rot — das verwirrt mich. Was bedeutet das genau?
- Für QB2.9.5 (Qualifikationsnachweis Pflegefachperson) weiß ich nach der Nutzung immer noch nicht, wie ich das prüfungsfest nachweise.
- Keine Erklärung, was "prüfungsfest" in diesem Kontext konkret bedeutet.
- Die Mappe zeigt QB2 als leer, obwohl ich da Probleme habe.

**Zahlungsbereitschaft:** 80€ sind für mich als Betriebsinhaber *grundsätzlich* akzeptabel, wenn ich damit eine C-Bewertung vermeide — das kostet mich sonst viel mehr. Aber ich bin nicht sicher, ob dieses Tool *allein* die Folgeprüfung sichert. Mit einem ausgefüllten Beispiel-Evaluierungsbogen und einem klaren "das sind Ihre 3 nächsten Schritte"-Flow würde ich sofort unterschreiben.

**Aktuelle Zahlungsbereitschaft:** 60€ (nicht 80€) — weil der Kernnutzen da ist, aber die letzte Meile ("wie setze ich das um?") fehlt.

---

## Top-3-Wünsche

1. **Ausgefülltes Muster-Dokument als Referenz:** Für den Maßnahmenevaluierungsbogen möchte ich ein vorausgefülltes Beispiel sehen (z. B. "C-Befund vom MD → Maßnahme: Einführung monatliches QM-Audit → Evaluation: Protokoll nach 3 Monaten"). Ein leeres Formular allein gibt mir zu wenig Orientierung.

2. **"Nächste 3 Schritte"-Flow nach dem Gap-Check:** Statt nur einer Lückenliste möchte ich nach dem Self-Check eine priorisierte Aktionsliste: "Schritt 1 in den nächsten 7 Tagen: Beratungsprotokoll ausdrucken, befüllen, Pflegedienstleitung unterschreiben lassen" — als konkreten Handlungsplan mit Zeitangabe.

3. **Qualifikationsnachweis-Modul:** Für QB2.9.5/QB2.10.5 fehlt ein spezifisches Dokument, das belegt, wer in meiner Einrichtung mit welcher Qualifikation berät. Eine Qualifikationsmatrix oder ein Nachweis-Template für die Pflegefachperson-Beratung wäre direkt nutzbar.

---

## Gesamturteil

**3,5 / 5**

**Begründung:**
- Stärken: Der Produktkern funktioniert — Onboarding, Self-Check, Gap-Identifikation, Template-Auswahl und PDF-Generierung laufen stabil und schnell. Die Gap-API liefert präzise Treffer für die eingegebenen Schwächen. Für technisch versierte Nutzer ist das ein solides Fundament.
- Schwächen: Die Dokumente bleiben zu generisch und leer. Der Nutzen für Jens — jemand mit konkretem Prüfungs-Trauma und sofortigem Handlungsdruck — liegt primär im "richtigen Formular", nicht in der Befüllung. Die Qualifikationsnachweislücke (QB2.9.5) wird vom System nicht sauber gelöst. Score-Anzeige vs. Ampel ist missverständlich. Mappe zeigt QB2-Dokument nicht an.
- Der Sprung von "nützlich" zu "unverzichtbar" braucht ausgefüllte Musterbeispiele und einen konkreten Handlungsplan nach dem Self-Check.

---

## Kernfazit (3 Sätze)

QPR-2026 identifiziert Jens Kowalskis C-Schwächen treffsicher und liefert für die beiden Kernthemen (Maßnahmenevaluierung, Beratungsdokumentation) strukturell korrekte, praxistaugliche Formularvorlagen, die bei echter Befüllung prüfungsfest wären. Die entscheidende Lücke: Die generierten Dokumente sind komplett leer — ohne Ausfüll-Anleitung oder Musterbeispiel fehlt dem unter Zeitdruck stehenden Inhaber genau die letzte Meile, die den Unterschied zwischen "Entwurf" und "MD-festem Nachweis" ausmacht. 80€ sind vertretbar, wenn der Nutzer versteht, dass er ein strukturiertes Gerüst kauft, das er noch befüllen muss — diese Erwartungslenkung fehlt aktuell im Produkt.
