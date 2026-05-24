# Persona-Test 03 — Lebensfreude Betreuungsdienst (Teil 1b)

**Datum:** 2026-05-24  
**Tester-Persona:** Aylin Demir, 34, Gründerin „Lebensfreude Betreuungsdienst"  
**Dienst:** Ambulanter Betreuungsdienst nach § 36 SGB XI, ~6 Betreuungskräfte, Neugründung  
**E-Mail:** p03.lebensfreude@qpr-test.de  
**Prüfteil:** 1b  
**Assessment-Ref:** 5e01614d056546ca847329bfa25231b8  
**Org-ID:** 22  

---

## Persona & Problem

Aylin Demir hat gerade „Lebensfreude Betreuungsdienst" gegründet — sechs Betreuungskräfte, alle nach § 53b SGB XI qualifiziert, Kern des Angebots sind soziale Teilhabe, Alltagsbegleitung und Beschäftigung für Menschen mit Pflegegrad. Aylin kennt die QPR-Systematik kaum. Ihr konkretes Problem:

- Sie weiß nicht, ob die Software „für echte Pflegedienste" gemacht ist und ob ihr als reiner Betreuungsdienst (kein Medikamente stellen, keine Körperpflege) der falsche Prüfteil vorgegeben wird.
- Als Neugründung fehlen ihr die meisten QM-Dokumente. Sie braucht eine klare Liste: Was muss ich bis zur ersten Prüfung haben?
- Sie fürchtet sich vor pflegerischen/medizinischen Formulierungen in Dokumenten, die bei einem Betreuungsdienst schlicht falsch wirken.

**Erwartung:** Die Software erkennt sie als Betreuungsdienst, stellt ihr ausschließlich 1b-relevante Fragen und Vorlagen bereit, und hilft ihr konkret zu verstehen, was ein kleiner Neudienst tun muss.

---

## Onboarding

### Technisch: funktioniert reibungslos
`POST /api/org/onboard` mit `"pruefteil":"1b"` → org_id 22, user_id 23, Rolle „inhaber". Kein Fehler, keine Wartezeit, 14-Tage-Trial automatisch aktiv (`trial_ends_at: 2026-06-07`).

### UX-Problem: Die 1b-Beschreibung ist irreführend

Die Onboarding-Seite zeigt für Prüfteil 1b folgende Erklärung:

> *„Nur Aktenbegutachtung ohne direkte Befragung (z. B. bei ausschließlich nachtbetreuenden Diensten oder auf Antrag)."*

Das trifft auf ambulante Betreuungsdienste nach § 36 SGB XI **nicht zu**. 1b ist das Standard-Prüfverfahren für Betreuungsdienste — nicht eine Sonderform für Nachtdienste. Aylin liest diese Erklärung und denkt: *„Das bin doch ich nicht — bin ich im falschen Prüfteil?"*

**Bewertung:** Das ist ein echter Blocker für Betreuungsdienste. Die Beschreibung spricht sie nicht an, sondern verwirrt. Ein Neugründer wird hier unsicher oder wählt versehentlich 1a.

**Auch problematisch:** Das Eingabefeld heißt **„Name des Pflegedienstes"** — Aylin führt aber keinen Pflegedienst, sondern einen Betreuungsdienst. Diese sprachliche Gleichsetzung fühlt sich ausschließend an.

---

## Readiness-Check (1b-Passung)

### Katalog-Inhalt: sehr gut
Der 1b-Katalog (Version 2026.2, gültig ab 1.7.2026) enthält 29 Items in 3 Qualitätsbereichen:

| QB | Titel | Typ | Items |
|----|-------|-----|-------|
| QB1 | Unabhängig zu prüfende Qualitätsaspekte | ABCD | 10 |
| QB2 | Sonstige Qualitätsaspekte (Freitext) | Freitext | 6 |
| QB3 | Einrichtungsbezogen: QM und Hygiene | Binär | 13 |

**Inhaltliche 1b-Passung der Fragen:** Sehr gut. Alle QB1-Fragen sprechen von „Betreuung", „Betreuungsdokumentation", „Alltagsgestaltung", „sozialen Kontakten". Keine einzige Frage zu Medikamenten, Wundversorgung oder körperlicher Pflege. Korrekte Verwendung von „versorgte Person" statt „Patient". Der evidence_hint nennt konsequent „Betreuungsdokumentation" als Nachweis.

**Besonders gelungen:**
- QB1.4 fragt explizit nach Tagesstrukturierung, Beschäftigungen und sozialen Kontakten — das ist Aylins Kernleistung.
- QB3.2.1 nennt ausdrücklich „für einen ambulanten Betreuungsdienst spezifischer Hygieneplan" — nicht einfach „Hygieneplan".
- QB3.3 verweist auf § 113 SGB XI als Maßstab für die verantwortliche Fachkraft.

**Kleines Fragezeichen:** QB1.3.1 fragt nach „abnehmender Selbstpflegefähigkeit" — das klingt pflegerisch. Der Kontext im help_text (Hinweis auf teilstationäre Angebote) klärt, dass es um Destabilisierung des Versorgungsumfelds geht. Für Betreuungsdienste wäre „Betreuungsfähigkeit" oder „Selbstständigkeit" treffender.

### Bewertungstypen: korrekt
- QB1: ABCD-Skala (richtig für personenbezogene Prüfung)
- QB2: Freitext ohne Score (richtig — QB2 ist explizit keine Defizitsuche)
- QB3: Binär ja/nein (richtig für einrichtungsbezogene Aspekte)

### Ergebnis als Neugründung
- Gesamtergebnis: **ROT** (Score 1.0 / schlechtester ABCD-Wert C in QB1)
- QB1: 4× C, 5× B, 1× A — realistisch für einen Dienst ohne Dokumentationssystem
- QB3: 9 von 13 „nein" — kein QM-Handbuch, kein Hygieneplan, keine Stellvertretung
- Gaps gesamt: **13**

Das Ergebnis trifft Aylins Realität gut: Als Neugründer fehlen fast alle formalen Strukturen, aber die praktische Betreuungsarbeit läuft gut (QB1.4.3 = A).

---

## Dokumente

### Erzeugte Dokumente und Beurteilung

#### 1. Qualifizierungsnachweis Betreuungskräfte (§ 53b SGB XI)
Template-ID: `qualifizierungsnachweis_betreuungskraft`  
**Das beste Dokument der Session.** Explizit auf § 53b SGB XI ausgerichtet, fordert 160 Unterrichtseinheiten + Orientierungspraktikum + 16h Jahresfortbildung. Tabelle mit Spalten: Name, Qualifizierungsabschluss, UE, Praktikum bestätigt, letzte Pflichtfortbildung. Genau das, was ein Betreuungsdienst für die QB3.3-Prüfung braucht.

**Einschränkung:** Da noch keine Mitarbeiterdaten importiert wurden, bleibt die Tabelle leer (Platzhalter-Reihen). Mit CSV-Import würde das besser.

#### 2. Betreuungsplanung (§ 36 SGB XI)
Template-ID: `betreuungsplanung_1b`  
Sehr gelungen. Formulierung im Zweck: *„kein medizinisch-pflegerischer Maßnahmenplan, sondern auf Alltagskompetenz, soziale Teilhabe und Wohlbefinden ausgerichtet"* — das ist genau die Abgrenzung, die Aylin braucht, um sich als Betreuungsdienst korrekt zu verorten. Spalten: Ziel (Alltag/Teilhabe/Wohlbefinden), Maßnahme, Häufigkeit, Evaluation, Ergebnis. Keine pflegerische Sprache.

#### 3. Betreuungsverlaufsdokumentation
Template-ID: `betreuungsverlaufsdokumentation`  
Gut. Aktivitäten-Beispiele passend: „Spaziergang, Gespräch, Gedächtnistraining, Begleitung zu Terminen, hauswirtschaftliche Unterstützung, soziale Teilhabe." Kein pflegerischer Überhang.

#### 4. Aufnahme- und Stammdatenbogen
Template-ID: `aufnahmebogen`  
Teilweise passend, teilweise zu pflegerisch für Aylin. Abschnitt 3 korrekt: Für 1b nur `Pflegesachleistung – pflegerische Betreuungsmaßnahmen (§ 36 SGB XI)` + Hinweis auf § 45a/§ 45b-Ausschluss. Aber Abschnitt 4 (Medizinische Informationen) enthält Sturzrisiko, Dekubitusrisiko, Schluckstörung, Desorientierung — das wirkt für einen Betreuungsdienst überdimensioniert und würde Aylin verunsichern (*„Soll ich als Betreuungsdienst wirklich den Dekubitusrisiko bewerten?"*). Abschnitt 5 heißt sogar noch „Hausarzt und medizinische Kontakte" — klingt sehr medizinisch. Unterschrift nennt „aufnehmende Pflegekraft" — bei Betreuungsdiensten heißt das besser „Betreuungsfachkraft" oder einfach „aufnehmende Kraft".

#### 5. Risikoassessment-Bogen
Template-ID: `risikoassessment_bogen`  
**Problematischer Fund.** Der Bogen enthält Braden-Skala (Dekubitus), MNA (Mangelernährung), NRS (Schmerzeinschätzung) — das sind klinische Pflegeinstrumente, die Betreuungskräfte nach § 53b SGB XI in der Regel **nicht** einsetzen und fachlich **nicht** einsetzen sollen. Das Template ist offensichtlich aus dem 1a-Bereich übernommen. Für 1b ist nur die Sektion „Weitere/offenkundige Risiken" (Abschnitt 7) relevant. Wenn Aylin diesen Bogen präsentiert bekommt, fragt sie sich ernsthaft, ob die Software wirklich für Betreuungsdienste gemacht ist.

**Kernfrage:** Wird dieser Bogen über `/api/generator/templates?item_code=QB1.2.1&qb_key=QB1` für 1b-Nutzer angeboten? Ja — er erscheint im Mapping für QB1.2.1. Das ist ein Fehler: Betreuungskräfte dürfen kein Dekubitus-Assessment durchführen. Hier fehlt entweder eine 1b-Variante oder ein deutlicher Hinweistext.

#### 6. Hygieneplan
Template-ID: `hygieneplan`  
Das Template ist 1b-sensitiv (`{% if pruefteil == "1b" %}` Bedingung vorhanden). Der Abschnitt über Behandlungspflege und MRE erscheint für 1b korrekt nicht. Passend. Das Geltungsbereich-Kapitel spricht von „pflegenahen Tätigkeiten" — für Betreuungsdienste sollte es „betreuungsnahe Tätigkeiten" heißen.

#### 7. QM-Handbuch
Template-ID: `qm_handbuch`, Klassifikation: HYBRID  
Korrekt generiert. Als Neugründerin ohne QM-Erfahrung ist das das wichtigste Dokument überhaupt. Inhalt konnte nicht vollständig aus PDF extrahiert werden (verschlüsselte Schrift-Einbettung), aber Template-Typ HYBRID (KI-generiertes Leitbild + Standard-Kapitel) ist vielversprechend. Der KI-generierte Teil (Leitbild, Organisationsbeschreibung) kann ohne Org-Stammdaten (Adresse, Leitungsname etc. fehlen noch) nur lückenhaft sein.

### Was fehlt als eigenständige Vorlage für 1b

Aus dem item_template_map sind für 1b weitere Templates referenziert, die nicht über die Lücken-Abfrage zugänglich waren:
- `angehoerigen_kommunikationsprotokoll` (QB2.1) — wichtig für Betreuungsdienste, häufiger Angehörigenkontakt
- `gewaltschutzkonzept` (QB2.2) — gesetzliche Pflicht, § 36 SGB XI
- `leistungsvertrag` (QB2.1.2) — Grundlage des Betreuungsverhältnisses
- `notfallplan` (QB1.2.3 / QB1.3.1)

Diese erscheinen nicht automatisch, solange QB2-Freitext-Items nicht als Lücken gelten (da Freitext kein Score hat). Aylin würde diese Dokumente ohne explizite Suche nicht finden.

---

## Mappe & PDF-Qualität

### Dokumentenmappe
- Generiert: 19 Seiten, 172 KB
- Enthält: alle freigegebenen/erzeugten Entwürfe inkl. Qualifizierungsnachweis, Hygieneplan, Aufnahmebogen, QM-Handbuch, Betreuungsplanung
- Sehr gute Dateigröße, professionell wirkend

### Readiness-Report
- 5 Seiten, 9,5 KB
- Kompakt und exportierbar

### PDF-Technologie
PDFs verwenden CIDFont-Einbettung mit komprimierten Streams — Text ist ohne installiertes Poppler/pdftotext nicht maschinell lesbar. Das ist unproblematisch für die Endnutzerin (öffnet normal in jedem PDF-Viewer), aber für automatisierte Inhaltstests (z. B. CI-Checks) eine Einschränkung.

### Dokumentstatus: alle „Entwurf"
Aylin sieht alle Dokumente mit `[ENTWURF]`-Präfix. Ein Freigabe-Workflow (Status → „freigegeben") existiert im Datenmodell, ist aber noch nicht aus der API nutzbar ohne manuelle Schritte. Für die QPR-Prüfung braucht sie freigegebene Dokumente — das muss klar kommuniziert werden.

---

## Zufriedenheit & Zahlungsbereitschaft

### Was Aylin als positiv erlebt

1. **1b-Fragen passen** — sie erkennt ihre Arbeit in den QB1-Fragen wieder (Tagesstruktur, soziale Kontakte, Alltagsgestaltung). Das nimmt die größte Angst: *„Die Fragen passen zu mir als Betreuungsdienst."*
2. **§ 53b-Dokument existiert** — das ist ein konkreter, sofort verwertbarer Mehrwert. Kein anderes Tool bietet das so spezifisch.
3. **Betreuungsplanung mit korrekter Abgrenzung** — der Satz „kein medizinisch-pflegerischer Maßnahmenplan" ist Goldwert für Betreuungsdienste.
4. **Lücken klar benannt** — 13 Gaps zeigen ihr genau, was fehlt. Das ist ehrlich und handlungsorientiert.
5. **14 Tage Trial ohne Kreditkarte** — Einstiegshürde sehr niedrig.

### Was Aylin stört

1. **Onboarding-Beschreibung 1b falsch** — „nachtbetreuende Dienste" trifft sie nicht. Sie würde 1b wahrscheinlich nicht wählen oder sich fragen, ob sie die Software überhaupt nutzen darf.
2. **„Pflegedienst" überall** — das Titelfeld, die Onboarding-Seite, die Unterschrift im Aufnahmebogen nennen alle „Pflegedienst" oder „Pflegekraft". Für eine Betreuungsdienstgründerin fühlt sich das aus wie ein System, das sie nicht meint.
3. **Risikoassessment mit Dekubitus-Skalen** — das schafft Verwirrung und Unsicherheit. Aylin könnte denken, sie müsse Dinge tun, die außerhalb ihrer fachlichen Erlaubnis liegen.
4. **QB2-Dokumente nicht automatisch vorgeschlagen** — die Freitext-Bereiche QB2 (Angehörigen-Kommunikation, Gewaltschutz) generieren keine automatischen Vorlagenvorschläge, obwohl die Templates existieren. Aylin findet sie nur durch manuelle Template-Abfrage.
5. **Org-Stammdaten leer** — QM-Handbuch und andere Dokumente enthalten viele `leitung_name`-Platzhalter, weil kein Onboarding-Schritt für Adresse/Leitungsname existiert. Für Aylin fühlt sich das unfertig an.
6. **Kein Betreuungsdienst-Erklärungs-Modus** — keine einzige Erklärung im Tool, was 1b von 1a unterscheidet, was § 36 SGB XI bedeutet, welche Dokumente bei einem Neugründer prioritär sind. Aylin braucht Orientierung, keine leere Checkliste.

### Zahlungsbereitschaft: 80 € / Monat

**Bedingte Bereitschaft.** Als Neugründerin mit 6 Kräften sind 80 €/Monat signifikant (~1-2 % Umsatz). Sie würde zahlen, wenn:
- Das System ihr klar sagt: „Als Betreuungsdienst nach § 36 SGB XI (1b) brauchst du diese 8 Dokumente — hier sind sie."
- Die Onboarding-Erklärung korrigiert wird (sonst findet sie das Tool gar nicht).
- Das §53b-Dokument fertig ausgefüllt generiert werden kann (mit CSV-Import der Mitarbeiterdaten).

Ohne diese Korrekturen: Aylin denkt, das System sei primär für Pflegedienste gebaut. Sie würde die 14 Tage nutzen, aber nicht konvertieren.

---

## Top-3-Wünsche

### Wunsch 1: Korrekte Erklärung von Prüfteil 1b im Onboarding
**Text-Korrektur in `onboarding/page.tsx`:**
```
Statt: "Nur Aktenbegutachtung ohne direkte Befragung (z. B. bei ausschließlich nachtbetreuenden Diensten oder auf Antrag)."
Besser: "Prüfverfahren für ambulante Betreuungsdienste nach § 36 SGB XI (Alltagsbegleitung, soziale Teilhabe, Betreuungsleistungen). Enthält QB1 (personenbezogen), QB2 (Freitext-Aspekte) und QB3 (QM & Hygiene)."
```
Außerdem: Eingabefeld „Name des Pflegedienstes" → „Name des Dienstes / der Einrichtung".

### Wunsch 2: 1b-angepasster Risikoassessment-Bogen (ohne Dekubitus/Schmerz/Ernährungs-Skalen)
Ein separates Template `risikoassessment_bogen_1b` mit nur den betreuungsrelevanten Risiken (Sturz — reduziert auf offenkundige Risiken, Umgebungsgefahren, soziale Isolation, Überforderung Hilfenetz) und ohne klinische Pflegeskalen. Alternativ: deutlicher Hinweis-Banner im bestehenden Bogen: *„Betreuungsdienste (1b): Die pflegerischen Skalen (Braden, MNA, BESD) sind nicht Ihre Prüfanforderung. Verwenden Sie nur Abschnitt 7."*

### Wunsch 3: Neugründer-Checkliste / Quick-Start für 1b
Eine priorisierte „Was brauche ich als 1b-Neugründer zuerst?"-Liste, die automatisch erscheint wenn: Prüfteil 1b + Dienst <6 Monate alt + viele QB3-Gaps. Priorisierung:
1. Qualifizierungsnachweis Betreuungskräfte (§ 53b) → sofort
2. Hygieneplan → sofort (Zulassungsvoraussetzung)
3. Leistungsvertrag/Betreuungsplanung → vor erster Klientin
4. Stellenbeschreibung verantwortliche Fachkraft → vor Prüfung
5. QM-Handbuch → 3 Monate vor Prüfung

---

## Gesamturteil

**3,5 / 5**

| Kriterium | Bewertung |
|-----------|-----------|
| 1b-Fragen inhaltlich korrekt | ++ |
| 1b-spezifische Dokumente vorhanden | + |
| Onboarding für Betreuungsdienste | - |
| Sprache „Betreuungsdienst" konsequent | - |
| Risikoassessment 1b-tauglich | -- |
| QB2-Dokumente automatisch erreichbar | - |
| Mappe/PDF-Qualität | + |
| Mehrwert für Neugründer | + |

### Stärken (was wirklich gut ist)
- Der Qualifizierungsnachweis nach § 53b SGB XI existiert und ist korrekt — das ist einzigartig und ein echter USP für Betreuungsdienste.
- Die Betreuungsplanung und -verlaufsdokumentation haben eine saubere inhaltliche Abgrenzung von pflegerischen Dokumenten.
- Das Katalog-Design (QB1 ABCD / QB2 Freitext ohne Score / QB3 binär) spiegelt die QPR-1b-Realität korrekt wider.

### Kritische Schwächen
- **Falsches Onboarding-Framing von 1b** ist ein echter Conversion-Killer für die Zielgruppe.
- **Risikoassessment-Bogen** enthält klinische Pflegeskalen, die Betreuungskräfte fachlich nicht anwenden dürfen — rechtliches Risiko.
- **Durchgängige Pflegedienst-Terminologie** macht das Produkt für Betreuungsdienste fremd.

---

## Kernfazit (3 Sätze)

QPR-2026 hat die 1b-Architektur fachlich solide umgesetzt: Die Prüffragen, Bewertungstypen und Kernvorlagen (Qualifizierungsnachweis §53b, Betreuungsplanung, Verlaufsdokumentation) sind inhaltlich korrekt auf Betreuungsdienste ausgerichtet und stellen einen echten Mehrwert dar. Der größte Blocker liegt jedoch im Onboarding: Die falsche Beschreibung von Prüfteil 1b als „Nachtdienst-Sonderverfahren" und die durchgängige Verwendung von „Pflegedienst" anstelle von „Betreuungsdienst" signalisieren der Zielgruppe, dass das Tool nicht für sie gebaut wurde — Aylin würde die Seite ohne weiteres verlassen. Mit drei überschaubaren Korrekturen (1b-Erklärungstext, Terminologie Betreuungsdienst, separater Risikoassessment für 1b) wäre das Produkt für Betreuungsdienste vollständig überzeugend und die 80 €/Monat klar gerechtfertigt.
