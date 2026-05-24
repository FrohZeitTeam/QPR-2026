# Persona-Test 08 — Heike Brand, „Erinnerung Betreuungsdienst"

**Datum:** 24.05.2026  
**Tester-ID:** Persona 08  
**Pruefteil:** 1b (Ambulanter Betreuungsdienst, §36 / §71 Abs. 1a SGB XI)  
**E-Mail:** p08.erinnerung@qpr-test.de  
**Assessment-ID:** 15 | **Public Token:** 47b87c78b0764e8cb9bd47c9bc5417ed

---

## Persona & Problem

Heike Brand (49) leitet „Erinnerung Betreuungsdienst" mit Schwerpunkt Demenzbetreuung nach §36 SGB XI. Zwölf Betreuungskräfte (alle mit 160h-Qualifikation), eigenständiger Einsatz in Privathaushalten, Schwerpunkt Menschen mit mittelgradiger bis schwerer Demenz.

**Kernproblem vor der Prüfung:** In Heikes Arbeitsalltag dreht sich fast alles um Demenz-spezifische Themen — Biographiearbeit, Validation, herausforderndes Verhalten (Weglaufen, Aggressivität, Tag-Nacht-Umkehr), Entlastung pflegender Angehöriger, Gewaltprävention in vulnerabler Patientengruppe. Sie fragt sich: *„Versteht diese Software, womit ich täglich arbeite — oder werde ich auf einem generischen Pflegedienst-Formular behandelt?"*

Konkrete Motivation für QPR-Software:
- Erstprüfung steht bevor (Dienst <3 Jahre); keine Erfahrung mit MD-Prüfung
- Unklarheit, welche Dokumentation für 1b wirklich erwartet wird
- Zeitdruck: 12 Kräfte, nur 8h/Woche für Leitungsaufgaben
- Budget: 80 € wäre für sie vertretbar, aber nur wenn der Demenz-Fokus erkennbar ist

---

## Onboarding

**Bewertung: Reibungslos und korrekt**

- Registrierung (`POST /api/org/onboard`) sofort erfolgreich, Org-ID 27, User-ID 28
- Pruefteil `1b` wurde korrekt erkannt; Katalog enthält ausschließlich 1b-Items (kein 1a-Mischmasch)
- Keinerlei Rückfrage, kein Fehler, keine 429-Drosselung

**Kritik:** Onboarding fragt nicht nach Spezialisierung (Demenz, körperliche Behinderung, psychische Erkrankung). Alle 1b-Dienste landen auf identischem Katalog. Für Heike wäre ein kurzer Schritt `„Schwerpunkt?"` hilfreich — nicht um andere Fragen zu stellen, sondern um Dokument-Templates gezielt zu priorisieren (z. B. Biographiebogen zuerst).

---

## Readiness-Check (Demenz/1b-Passung)

### Katalog-Analyse: Trifft er Demenz-Themen?

**Gesamtbefund: Teilweise — Grundgerüst passt für 1b, Demenz-Tiefe fehlt.**

#### Was gut funktioniert

| Thema | Item | Bewertung |
|---|---|---|
| Tagesstrukturierung | QB1.4.2 | Explizit im Text; Formulierung deckt Demenz-Bedarf |
| Biographie / Interessen | QB1.4.1 | Vorhanden; Hinweis auf Dokumentationspflicht |
| Alltagsgestaltung / Teilhabe | QB1.4.3 | Explizit inkl. Aktivitäten (Musik, Gespräch, Termine) |
| Angehörigenarbeit | QB2.1.x | Alle 3 Items vorhanden; zentral für Demenz |
| Gewaltschutz | QB2.2.x | 3 Items inkl. Unsicherheiten, passend als Beratungsanlass |
| Destabilisierung des Hilfenetzes | QB1.3.x | Sehr relevant bei Demenz; gut formuliert |
| Risikomanagement | QB1.2.x | Offenkundige Risiken explizit (ohne Assessmentschritte) |

#### Was fehlt / nicht ausreichend adressiert wird

1. **„Herausforderndes Verhalten"** — kein einziges Item verwendet diesen Begriff. Aggressivität, Weglaufen, Tag-Nacht-Umkehr sind für Heikes Dienst tägliche Realität; im Katalog tauchen sie nur implizit unter „Risiken" auf. Keine spezifische Frage, ob der Dienst ein Konzept für herausforderndes Verhalten hat.

2. **Validation / personenzentrierte Kommunikation bei Demenz** — der Katalog ist sprachlich neutral (versorgte Person, Einschränkungen, Ressourcen). Kein Hinweis auf evidenzbasierte Demenz-Kommunikation (z. B. Validation nach Feil, Naomi Feil). Das DNQP-Expertenstandard „Beziehungsgestaltung bei Menschen mit Demenz" (2019) wird nirgends erwähnt.

3. **Freiheitsbeschränkende Maßnahmen (FEM)** — der QB2.2-Text nennt zwar „vermeidbare Einschränkungen der Freiheit/Autonomie", aber kein eigenes Item zu FEM-Dokumentation (richterlicher Beschluss, Betreuungsgericht). Bei Demenz-Betreuung ein hochrelevantes Thema; aktuell nur indirekt über QB2.2.

4. **Qualifikationsnachweis Demenz-Spezifik** — QB3.3.1 prüft nur Grundqualifikation (§113 SGB XI), nicht die Zusatzqualifikation für Demenzbetreuung (120h-Kurs oder Vergleichbares). Für einen Demenz-Spezialisten-Dienst eine wichtige Differenzierung.

5. **DNQP-Bezug** — der gesamte Katalog enthält keinen Hinweis auf DNQP-Expertenstandards. Für §36/1b-Dienste sind dies zwar keine formale Pflicht, aber ihr Fehlen signalisiert: *„Ihr seid nicht Pflege."* Heike kennt den DNQP-Standard Demenz — dass er hier nicht auftaucht, irritiert sie.

### Lücken-Analyse

Das System identifizierte korrekt 2 Gaps:
- **QB3.1.4:** Keine systematische Wirkungsprüfung von QM-Maßnahmen (ehrlich eingetragen: `nein`)
- **QB3.3.4:** Zu wenig Leitungszeit für 12 Betreuungskräfte (ehrlich eingetragen: `nein`)

**Heikes Reaktion:** Die Gaps sind real und richtig erkannt. Aber die Software stellt keine weiterführende Frage, was das konkret bedeutet oder welche Handlungsoptionen bestehen (z. B. „Erwägen Sie, den Leitungsanteil auf mind. 20h/Woche anzuheben"). Die Lückenliste zeigt Item-Code + Nachweishinweis — das ist nützlich, aber karg.

### Freitextfelder QB2

Die QB2-Freitextfelder sind für Heike die interessantesten, weil sie hier echte Demenz-Erfahrung einbringen kann (herausforderndes Verhalten vs. Gewalt durch Angehörige, Unsicherheit beim Betreuungsrecht). Die Felder nehmen ihre Eingaben entgegen — es gibt aber keinerlei KI-Analyse, keine Rückmeldung, keine Empfehlung. Input verschwindet ins System ohne erkennbaren Mehrwert. Das ist eine vertane Chance.

---

## Dokumente

### Erzeugte Dokumente

| Doc-ID | Titel | Typ | Seiten | Bewertung |
|---|---|---|---|---|
| 49 | Betreuungsplanung (§36 SGB XI) | Template | 3 | Gut für 1b, aber generisch |
| 50 | Betreuungsverlaufsdokumentation | Template | 3 | Zweckmäßig, brauchbar |
| 52 | Pflege-/Betreuungsanamnese | Template | 4 | Bestes Dokument; Biographie-Abschnitt vorhanden |
| 53 | Aufnahme- und Stammdatenbogen | Template | 3 | Standard, kein Demenz-Fokus |
| — | Gewaltschutzkonzept | KI (N/V) | — | **Fehler: KI-Vorlage nicht verfügbar** |

### Bewertung je Dokument

**Pflege-/Betreuungsanamnese (Doc 52) — 4/5**

Das stärkste Dokument. Enthält: Biographie und Lebenslauf (explizit), Gewohnheiten/Tagesablauf, Wünsche und Präferenzen, Kognition/Kommunikation, Schlaf/Tag-Nacht-Rhythmus, Ressourcen. Das ist demenzrelevant. Heike würde dieses Formular mit wenigen Ergänzungen verwenden können.

**Fehlend:** Kein Feld für Diagnose/Stadium der Demenz, kein Feld für bekannte Trigger von herausforderndem Verhalten, kein Hinweis auf Schmerzerfassung bei kommunikationseingeschränkten Menschen.

**Betreuungsplanung (Doc 49) — 3/5**

Formal korrekt für 1b (kein Pflege-Maßnahmenplan, explizit Alltagskompetenz/Teilhabe/Wohlbefinden betont). Die Tabelle „Ziel / Maßnahmen / Häufigkeit / Evaluation" ist verwendbar. Aber: Keine Zeile für demenzspezifische Besonderheiten (kognitive Veränderungen, gute Tageszeiten, Stimmungsschwankungen). Als generisches Formular okay, als Demenz-Betreuungsplanung ausbaufähig.

**Betreuungsverlaufsdokumentation (Doc 50) — 3/5**

Brauchbar. Aktivitätenbeispiele in der Hilfslinie: *„Spaziergang, Gespräch, Gedächtnistraining, Begleitung zu Terminen, hauswirtschaftliche Unterstützung, soziale Teilhabe."* Das ist 1b-korrekt und zeigt, dass die Entwickler den Kontext kennen. Kein eigenes Feld für Verhaltensbeobachtung (z. B. Agitation, Unruhe) — für Demenz-Dienste ein Manko.

**Gewaltschutzkonzept — 0/5 (Verfügbarkeit)**

```
"detail": "Diese Vorlage wird KI-gestützt erstellt und ist derzeit nicht verfügbar."
```

Dieser Fehler trifft Heike direkt: Gewaltschutz ist ihr erklärtes Thema, das Gewaltschutzkonzept wird im Checklisten-Bereich der Mappe als fehlend aufgeführt (`QB2`), aber das entsprechende Template ist nicht nutzbar. Das ist ein erheblicher Produktionsfehler für 1b-Dienste.

**Aufnahmebogen (Doc 53) — 3/5**

Standard-Formular, solide. Kein Demenz-Spezifik. Würde Heike ergänzen müssen.

### Gesamtfazit Dokumente

Die Templates sind für §36/1b korrekt ausgerichtet (kein Verwechseln mit 1a-Pflege). Aktivitäten-Orientierung und Tagesstruktur sind erkennbar. Aber die Demenz-Tiefe fehlt: kein Biographiebogen mit Demenz-Profil, kein Konzept für herausforderndes Verhalten, kein FEM-Protokoll-Formular, kein verfügbares Gewaltschutzkonzept.

---

## Mappe & PDF-Qualität

### Mappe (mappe.pdf — 16 Seiten, 140 KB)

**Struktur:**
- Deckblatt mit korrekter Einrichtungsbezeichnung und Prüfteil-Angabe (1b)
- Inhaltsverzeichnis mit Dokumentenliste je QB
- Offene-Punkte-Checkliste (QB1/QB2/QB3)
- 4 generierte Dokument-Entwürfe eingebunden

**Positiv:**
- IK-Nummer und Anschrift werden korrekt als `[bitte im Org-Profil eintragen]` markiert — kein falscher Eindruck der Vollständigkeit
- ENTWURF-Wasserzeichen auf allen Seiten — saubere Haftungsabgrenzung
- QB2-Checkliste nennt FEM-Dokumentation und Gewaltpräventions-Schulungsnachweise explizit als offene Punkte — gut

**Kritik:**
- QB2-Bereich in der Mappe: `„Noch keine Dokumente vorhanden — bitte ergänzen"` — das Gewaltschutzkonzept fehlt, weil die KI-Vorlage nicht verfügbar ist. Die Lücke ist sichtbar, aber die Nutzerin weiß nicht warum.
- QB3-Bereich ebenfalls leer; QM-Handbuch und Maßnahmenevaluierungsbogen wurden nicht generiert (Heike hat das nicht versucht, wäre aber relevant für die 2 Gaps)
- Keine Zusammenfassung der Selbsteinschätzung in der Mappe (z. B. QB1: 5× A, 5× B)

**PDF-Qualität:** ReportLab, Version 1.7, A4, technisch einwandfrei. Keine Schriftprobleme, Wasserzeichen konsistent. Kein Lesezeichen/PDF-Outline für Navigation.

### Readiness-Report (report.pdf — 5 Seiten, 8 KB)

Kompakt, klar strukturiert. Zeigt Verteilung (5× A, 5× B für QB1), Bearbeitung QB2, QB3-Status und Lückenliste. Korrekt und ehrlich. Die Freitexte aus QB2 tauchen im Report nicht auf — Heike würde ihre eigenen Beobachtungen gerne gespiegelt sehen.

---

## Zufriedenheit & Zahlungsbereitschaft

### Positiv erlebt

1. Onboarding war in unter 2 Minuten erledigt — sehr gut für eine vielbeschäftigte Leiterin
2. Pruefteil 1b korrekt; keine Pflegedienst-Verwirrung
3. Betreuungsanamnese hat Biographie-Sektion — das hat Heike überrascht und gefreut
4. Verlaufsdokumentation nennt explizit Gedächtnistraining als Aktivität
5. Mappe mit Checkliste nützlich — spart 1h Selbstrecherche

### Negativ erlebt

1. **Gewaltschutzkonzept KI-Fehler** — ausgerechnet Heikes Kernthema ist nicht verfügbar. Das hinterlässt den stärksten negativen Eindruck.
2. **Keine Demenz-spezifische Sprache** — „herausforderndes Verhalten", „Validation", „DNQP Demenz" tauchen nirgends auf. Heike fühlt sich als generischer 1b-Dienst behandelt.
3. **Freitextfeld QB2 — kein Feedback** — sie gibt differenzierte Informationen ein, erhält keinerlei Rückmeldung. Das fühlt sich wie ins Leere schreiben an.
4. **Lücke QB3.3.4 (Leitungszeit)** — das System zeigt das Problem, schlägt aber keine Lösung vor. Ein Satz wie „Empfehlung: Leitungsanteil mind. 20h für >10 Betreuungskräfte (QRR 2024)" wäre hilfreich.
5. **Kein Biographiebogen mit Demenz-Profil** — die Anamnese hat einen Biographie-Abschnitt, aber kein eigenes Modul „Demenz-Profil" (bekannte Trigger, Lieblingsbeschäftigung früher, Beruhigungsstrategien).

### Zahlungsbereitschaft

**Ja, aber mit Vorbehalt.**

> „80 Euro zahle ich, wenn das Gewaltschutzkonzept funktioniert und ich ein ordentliches Demenz-Profil-Formular bekomme. So wie jetzt wäre ich skeptisch. Die Betreuungsanamnese hat mich positiv überrascht, aber das reicht noch nicht. Die Software weiß, dass ich ein 1b-Dienst bin — aber nicht, dass ich ein *Demenz*-Dienst bin."

Zahlungsbereitschaft auf Skala 1–5: **3/5** (würde bei einem Demenz-Update auf 4–5 steigen)

---

## Top-3-Wünsche

### 1. Demenz-Profil-Modul in der Anamnese

Ein eigenes Formular oder ein Zusatzabschnitt in der Pflege-/Betreuungsanamnese: bekannte Trigger für herausforderndes Verhalten, validierter Biographiebogen (Lebensgeschichte strukturiert für Demenz-Betreuung), gute Tageszeiten / Rhythmus, bevorzugte Beruhigungsstrategien. Referenz: DNQP Expertenstandard „Beziehungsgestaltung bei Menschen mit Demenz" (2019).

### 2. Gewaltschutzkonzept verfügbar machen + Demenz-Spezifik

Das KI-Template muss funktionieren — und sollte einen Absatz zu „Abgrenzung herausforderndes Verhalten (Demenz-bedingt) vs. Gewalt durch Angehörige" enthalten. Für Heikes Dienst ist dieser Unterschied der tägliche Knackpunkt. Außerdem: FEM-Protokollformular (Freiheitsbeschränkende Maßnahmen mit richterlichem Beschluss).

### 3. Freitext-Feedback / Hinweise in QB2

Wenn die Nutzerin in QB2.2.3 schreibt „Hauptunsicherheit: Abgrenzung herausforderndes Verhalten vs. Gewalt", sollte die Software darauf reagieren — z. B. mit einem Hinweis auf das Gewaltschutzkonzept-Template oder einer kurzen Orientierungshilfe. Heute fühlt es sich an, als würde niemand zuhören.

---

## Gesamturteil

**3 / 5**

### Begründung

| Kriterium | Punkte |
|---|---|
| Onboarding & Technik | 5/5 |
| 1b-Katalog Vollständigkeit | 3/5 |
| Demenz-Spezifik (Katalog) | 2/5 |
| Dokument-Qualität | 3/5 |
| Mappe & Report | 3/5 |
| Fehlerfreiheit | 2/5 (Gewaltschutzkonzept defekt) |
| Verstandenes Spezialistentum | 2/5 |
| **Gesamt** | **3/5** |

---

## Kernfazit (3 Sätze)

QPR-2026 ist für 1b-Betreuungsdienste grundsolide aufgestellt — Pruefteil-Trennung, Tagesstruktur-Orientierung und Biographie-Abschnitt zeigen, dass die Entwickler den §36-Kontext kennen. Für einen Demenz-Spezialisten-Dienst bleibt jedoch der entscheidende Schritt aus: „herausforderndes Verhalten", Validation, DNQP-Demenz-Standard und ein funktionierendes Gewaltschutzkonzept fehlen oder sind defekt, was Heike Brand das Gefühl gibt, als generischer Betreuungsdienst ohne Spezialisierung behandelt zu werden. Mit einem Demenz-Profil-Modul, repariertem Gewaltschutzkonzept und QB2-Freitext-Feedback würde sie 80 € zahlen und weiterempfehlen — ohne diese Ergänzungen ist sie unentschieden.
