# Persona-Test 02 — Tobias Reuter, VitalPlus Pflegedienst

**Durchgeführt:** 24.05.2026  
**API-Basis:** https://qpr.froehlichdienste.de  
**User-ID:** 22 · **Org-ID:** 21 · **Assessment-ID:** 10 · **Public-Token:** `6c530c1973e94381b41a0b96f594bd53`

---

## Persona & Problem

Tobias Reuter (41) ist QM-Beauftragter bei VitalPlus Pflegedienst, einem städtischen Pflegedienst der Größenklasse Teil 1a mit ca. 35 Mitarbeitenden. Er hat bereits ein QM-Handbuch, kennt die QPR-Systematik und arbeitet strukturiert. Sein konkretes Problem: Die MD-Qualitätsprüfung steht (gültig ab 01.07.2026) und er braucht eine **prüffertige Dokumentenmappe** sowie eine klare Sicht auf offene Lücken, ohne monatelange Handarbeit. Er erwartet von QPR-2026:

1. Den Readiness-Check als fachlich verlässliches Selbstbewertungsinstrument
2. Korrekte, normkonforme Dokumentenvorlagen (kein Copy-Paste aus dem Internet)
3. Eine zusammenhängende Prüfungsmappe, die beim MD-Prüfer als ordentlich wahrgenommen wird

Als QM-Profi ist er kritischer als ein Einsteiger: Er prüft Normzitate, erkennt unscharfe Formulierungen und akzeptiert keine Vorlagen, die er selbst noch vollständig überarbeiten muss.

---

## Onboarding

**Befund:** Reibungslos. `POST /api/org/onboard` mit den korrekten Feldern (`org_name`, `pruefteil`, `email`, `password`, `first_name`, `last_name`) lieferte sofort ein vollständiges User-Objekt zurück (HTTP 200, ~300 ms).

**Positiv:**
- Kein E-Mail-Bestätigungsschritt erforderlich — Sofortstart, sehr gut für schnelle Demos
- Pruefteil `1a` wird korrekt übernommen, Katalog-Version 2026.2 (gültig ab 01.07.2026) wird automatisch zugeordnet

**Kritisch:**
- Fehlende Felder bei Onboarding: IK-Nummer, Anschrift, Bundesland. In der generierten Mappe stehen dann `[bitte im Org-Profil eintragen]`-Platzhalter — das wirkt unprofessionell und ist beim MD ein sofort sichtbarer Mangel.
- Kein Schritt "Org-Profil vervollständigen" nach Onboarding — kein Hinweis, dass IK-Nummer und Anschrift noch fehlen.
- Pruefteil-Auswahl beim Onboarding impliziert, dass AKI (QB3.2) und pHKP (QB3.3) ebenfalls im Readiness-Check erscheinen — obwohl ein Standard-Dienst der Klasse 1a diese Leistungen nicht erbringt. Hier fehlt ein optionaler Leistungsfilter ("Erbringt Ihr Dienst AKI/pHKP?").

**Bewertung Onboarding: 3/5** — technisch solide, aber fehlende Org-Stammdaten und kein Leistungsfilter für spezialisierte QB3-Bereiche.

---

## Readiness-Check (Fachkritik)

### Katalogstruktur
- **Version:** 2026.2 · **21 Aspekte** · **84 Items** — entspricht der QPR 2025 MDS-Struktur für ambulante Pflege
- **3 Bewertungstypen:** ABCD (54 Items), binär ja/nein (15 Items), freitext/erfuellt/entfaellt (15 Items)

### Fachliche Stärken des Katalogs

**QB1–QB3 (ABCD):** Die Formulierungen orientieren sich erkennbar an der MDS-QPR-Quelle. Die `help_text`-Felder sind informativ und enthalten teilweise C/D-Trigger-Hinweise (z. B. `QB1.2.1`: "D: z. B. vermeidbares Sturzereignis"; `QB2.8.2`: "C: Tagesstruktur nicht schriftlich fixiert"). Das ist für die Selbstbewertung hilfreich.

**QB3.1 HKP:** Korrekte Zuordnung zu HKP-RL Ziffer 6–31d mit Hinweis auf den gemeinsamen Prüfkern. Die 4 Leitfragen je Maßnahme sind systemkonform abgebildet.

**QB5.2 (Hygiene):** Korrekte Verweise auf RKI/KRINKO-Empfehlungen in `help_text` QB5.2.2. QB5.2.3 hat keinen Erläuterungstext ("Erläuterungstext zu dieser Frage fehlt im Quelltext") — das ist transparent dokumentiert, aber lückenhaft.

**QB5.3:** Korrekter Bezug auf § 113 SGB XI, Rahmenempfehlungen § 132a/§ 132l SGB V.

### Fachliche Mängel und offene Fragen

**1. QB5.1.2 — Expertenstandards:** Der `help_text` lautet lediglich "Nutzung fachlicher Standards im internen QM." — das ist für ein binäres Item mit solcher Tragweite zu dünn. Fehlende Konkretisierung: Welche DNQP-Expertenstandards sind Pflicht? (Sturzprophylaxe, Dekubitus, Schmerz, Kontinenz, Ernährung, Entlassmanagement, Beziehungsgestaltung Demenz). Das hilft einem unkundigen Nutzer nicht weiter; auch einem Profi fehlt die Normgrundlage für die Dokumentengenerierung.

**2. QB2.6.2 — interne Wortlautabweichung:** `help_text` enthält explizit `[?] Wortlaut-Abweichung Quelle: LF2 'bedarfs-/bedürfnisgerecht' vs. Erläuterung 'ausreichende, bedürfnisgerechte'`. Diese Transparenz ist positiv; das zugrundeliegende Problem in der Quelldokumentation sollte jedoch bis 01.07.2026 aufgelöst werden.

**3. QB2.10.4 — Inkonsistenz:** `help_text` markiert ebenfalls ein `[?]`: "Wortlaut-Abweichung Quelle: LF4 'Selbstpflegekompetenz' vs. Erläuterungs-Überschrift 'Pflegekompetenz'". Als QM-Profi beunruhigt mich das — was gilt im Prüfgespräch?

**4. QB4.2.3 — Scope unklar:** `help_text` sagt `[?] Bezug des Felds (nur QB4 oder gesamte Prüfung) nicht eindeutig`. Das ist eine echte fachliche Lücke, die bei der MD-Prüfung zu Verwirrung führen kann.

**5. QB2.9.4 vs. QB2.10.4 — keine Filterfunktion:** Beide Items fragen nach der Kompetenzentwicklungserfassung und sind mit `negative_folgen: true` als Lücke markiert. Das System kann (korrekt) nicht wissen, ob diese Items für einen bestimmten Versorgungskontext überhaupt relevant sind. Ein Filterhinweis ("nur wenn Anleitung/Beratung expliziter Auftrag") fehlt im Frontend-Flow — im `help_text` steht er, aber Tobias muss ihn aktiv lesen.

**6. QB3.2/QB3.3 — kein Leistungsfilter:** Alle 15 Items für AKI und pHKP erscheinen im Readiness-Check, obwohl VitalPlus diese Leistungen nicht erbringt. Mit `status: D` zu antworten ("nicht erbracht") ist ein Workaround, keine saubere Lösung. Diese Items werden konsequent als "Gaps" gewertet (total_gaps: 21, davon 15 AKI/pHKP-D-Items). Das verfälscht den Gesamteindruck erheblich.

**7. Antwortlogik ABCD:** Die Kodierung ist korrekt (A=trifft vollständig zu, B=überwiegend, C=teilweise mit Problemen, D=nicht/schwerwiegend). Was fehlt: Ein Hinweis, dass bei `negative_folgen: true` automatisch Eskalation/Priorisierung ausgelöst werden sollte. In der Gaps-API erscheinen alle C/D-Items, aber ohne Prioritätsstufe oder Ampelfarbe im Bericht.

**Readiness-Check Fachurteil: 3,5/5** — QPR-konforme Katalogstruktur, korrekte Item-Kodierung, aber mehrere dokumentierte `[?]`-Stellen, dünner Normbezug bei QB5.1.2 und kein Leistungsfilter für QB3.2/QB3.3.

---

## Dokumente (Inhalts-/Normurteil)

### Generierte Template-Übersicht

| Template-ID | Typ | KI? | Extra-Felder |
|---|---|---|---|
| `massnahmen_evaluierungsbogen` | Formular | TEMPLATE | keine |
| `leitlinien_nutzungsnachweis` | Nachweis | TEMPLATE | keine |
| `hygieneplan` | Plan | TEMPLATE | leitung_name, individuelle_prozesse |
| `verfahrensanweisung_sop` | SOP | KI | thema, leitung_name, individuelle_prozesse |
| `risikomanagement_konzept` | Konzept | KI | leitung_name, individuelle_prozesse |

### Verfügbarkeitsprobleme

Die KI-gestützten Templates (`verfahrensanweisung_sop`, `risikomanagement_konzept`) liefern bei Generierung die Fehlermeldung `"Diese Vorlage wird KI-gestützt erstellt und ist derzeit nicht verfügbar."` — für Tobias ein klarer Produktionsmangel. Gerade die Verfahrensanweisung (SOP) wäre das wertvollste Dokument für die Hygienlücke (QB5.2.4).

### Erfolgreich generierte Dokumente

**Doc-ID 51 — Maßnahmenevaluierungsbogen** (template: `massnahmen_evaluierungsbogen`)
- 4 Seiten, 37 KB, für QB5.1.3/5.1.4 (PDCA-Nachweis)
- Korrekte QB-Zuordnung (QB5), status=`entwurf`, slot_key=`null`
- **Problem:** Das PDF ist mit RC4-128 (V=2, R=3, /Length 128) verschlüsselt, obwohl kein Passwortschutz für den Anwender vorgesehen scheint. Der Fehler liegt in der PDF-Generierungsbibliothek. Das PDF öffnet sich in Standard-PDF-Readern ohne Passwort, ist aber programmatisch nicht ohne weiteres lesbar und kann nicht per `pdftotext` weiterverarbeitet werden. Für die Praxis kein Blocker, aber ein Zeichen von Qualitätsmangel in der PDF-Ausgabe.
- **Inhalt:** Nicht zugänglich durch Verschlüsselung — Qualitätsbeurteilung nicht möglich via API-Test.

**Doc-ID 55 — Nachweis Nutzung von Expertenstandards & Leitlinien** (template: `leitlinien_nutzungsnachweis`)
- 36 KB, für QB5.1.2
- Gleiche Verschlüsselungsproblematik
- **Konzeptueller Kritikpunkt:** QB5.1.2 fragt nur binär "ja/nein". Der Nachweis sollte die 7 DNQP-Expertenstandards explizit auflisten und abhaken. Ohne diese Konkretisierung im Template ist das Dokument beim MD-Prüfer nicht überzeugend — er wird fragen: "Welche Standards konkret?"

**Doc-ID 56 — Hygieneplan** (template: `hygieneplan`)
- 32 KB, `slot_key: "qb5.hygieneplan"` — korrekte Slot-Zuordnung
- Für QB5.2.1/5.2.2: Bezug auf § 36 IfSG in der Beschreibung korrekt
- **Positiv:** `leitung_name: "Tobias Reuter"` und `individuelle_prozesse` wurden übergeben. Ob diese im PDF tatsächlich eingebettet sind, ist wegen Verschlüsselung nicht verifizierbar.
- **Kritikpunkt QM-Profi:** Der Hygieneplan nach § 36 IfSG muss Bezug auf aktuelle KRINKO-Empfehlungen nehmen (Händehygiene 2016, Aufbereitung von Medizinprodukten, i.v.-Katheter etc.). Ob das Template diesen Bezug enthält, ist nicht prüfbar.

### Template-Lücken aus QM-Profi-Perspektive

Folgende für Teil 1a prüfrelevante Vorlagen fehlen im Katalog vollständig:

1. **Pflegeprozessformular mit Wirksamkeitsnachweis** — QB2.1/2.2/2.3 fordern explizit Wirksamkeitsprüfung; das vorhandene `pflegeplanung`-Template (QB2) ist ABCD-basiert, aber es fehlt ein Verlaufs-/Evaluationsblatt
2. **Kontinenzassessment-Bogen** — QB2.7.1 verweist auf DNQP-Expertenstandard Kontinenzförderung; kein Template vorhanden
3. **Ernährungs-Screening (MNA o.ä.)** — QB2.6.1 verweist auf Expertenstandard Ernährungsmanagement; kein Template
4. **Kompetenzentwicklungs-Dokumentation** für QB2.9.4 und QB2.10.4 (die echten Lücken des Dienstes); es gibt kein spezifisches Template
5. **Wunddokumentations-Formular** — für QB3.1 essentiell, fehlt in QB3-Templates
6. **Beschwerde-/CIRS-Auswertungsprotokoll** — der vorhandene `cirs_meldebogen` ist ein Blanko-Erfassungsformular, kein Auswertungsprotokoll für QB5.1.3/5.1.4

**Dokumente-Urteil: 2,5/5** — Gute Auswahl an Strukturvorlagen, aber KI-Templates nicht verfügbar, PDFs technisch verschlüsselt (inhaltlich nicht prüfbar), und wichtige QB2-/QB3-Templates (Kontinenz, Ernährung, Wunde) fehlen komplett.

---

## Mappe & PDF-Qualität

### Mappe (POST /api/documents/mappe.pdf)

Generierte Mappe: 13 Seiten, 108 KB, **nicht** verschlüsselt (im Gegensatz zu den Einzeldokumenten).

**Titelseite (lesbar):**
```
QPR-2026 — Prüfungsmappe
Einrichtung: VitalPlus Pflegedienst
IK-Nummer: [bitte im Org-Profil eintragen]   ← PROBLEM
Anschrift: [bitte im Org-Profil eintragen]    ← PROBLEM
Prüfteil: Teil 1a – Ambulanter Pflegedienst (§ 71 Abs. 1 SGB XI)
Erstellt am: 24.05.2026 09:26 Uhr
```

**Inhaltsverzeichnis:** QB1–QB4 zeigen `"Noch keine Dokumente vorhanden — bitte ergänzen"` für alle 4 QBs. Nur QB5 hat 3 Dokumente. Das ist korrekt, weil Tobias nur QB5-Dokumente generiert hat — aber für einen MD-Prüfer sieht eine Mappe, die für 4 von 5 QBs leer ist, wie ein unfertiges Produkt aus.

**Checkliste offene Punkte (Seite 2):** Sehr gut strukturiert und vollständig:
- QB1: Pflege-/Betreuungsanamnese, Risikoassessments, Sturz-/Ereignisprotokolle
- QB2: Pflege-/Betreuungsplanung, Leistungsnachweise
- QB3: Medikamentenplan, Wunddokumentation, Verordnungen
- QB4: FEM-Dokumentation, Meldeprotokolle, Schulungsnachweise Gewaltprävention
- QB5: Dienstpläne, Personalakten, Fortbildungsnachweise, Audit-Protokolle

Diese Checkliste ist das **stärkste Einzelelement** des Produkts — sie gibt genau das, was Tobias braucht: eine handlungsorientierte Gap-Liste, die als Arbeitszettel für die Prüfungsvorbereitung dient.

**Kritisch:**
1. **IK-Nummer und Anschrift fehlen** — beim MD ist das Deckblatt das erste, was gesehen wird. Platzhalter dort sind inakzeptabel.
2. **Entwurfs-Stempel ohne Datum:** Alle Dokumente tragen `[ENTWURF]` im Titel, aber das Datum der Freigabe fehlt (valid_from = null, released_at = null). Eine Mappe mit ausschließlich Entwürfen ist beim MD formal nicht einreichbar.
3. **Gültigkeitsangabe leer:** In der Mappe steht `(gültig: )` — leeres Feld. Das ist ein offensichtlicher Darstellungsfehler.
4. **Kein Qualifikationsnachweis-Bereich:** Die Mappe enthält keinen dedizierten Abschnitt für Personalqualifikationen (QB5.3.1–5.3.3), obwohl diese binär bewertet wurden und Nachweise beim MD vorgelegt werden müssen.

### Report PDF (GET /api/readiness/assessments/{ref}/report.pdf)

7 Seiten, 14 KB, ReportLab, ASCII85+FlateDecode — gut lesbar.

**Stärken:**
- Seite 1: Coverblatt mit Org-Name, Assessment-ID, Erstellungsdatum
- QB-weise Übersicht mit Status-Farben (A=grün, B=orange, C/D=rot)
- Verteilungszeile pro QB: z.B. QB1: "6× A · 3× B (kritischster Punkt: B)"
- Footer: "QPR-2026 Readiness-Report — vertraulich | Seite 2 | 24.05.2026"

**Mängel:**
- Kriteriumstexte im Report werden abgeschnitten ("..."), ohne dass die vollständige Frage lesbar ist
- Keine Seite "Handlungsempfehlungen" — nur Statusliste, keine Maßnahmenvorschläge
- Keine Fortschrittsanzeige (z.B. "12/21 Aspekte ohne Lücken")
- Keine Zusammenfassungsseite mit Gesamtampel/Risikoscore

**Mappe & PDF-Qualität: 2,5/5** — Konzept der Checkliste ist gut; aber Platzhalter für IK/Anschrift, leere Gültigkeitsangaben, ausschließlich Entwürfe und fehlende QB1–QB4-Dokumente machen die Mappe nicht prüffertig.

---

## Zufriedenheit & Zahlungsbereitschaft

**Nüchterne Einschätzung aus QM-Profi-Sicht:**

Was QPR-2026 gut macht:
- Onboarding in 30 Sekunden, keine IT-Hürden
- Readiness-Check mit 84 Items deckt die QPR-Systematik strukturell korrekt ab
- Checkliste offener Punkte ist praktisch nützlich
- Template-Bibliothek für QB5 ist umfangreich (17 Templates)
- Prüfteil-Zuordnung und Katalog-Versionierung sind korrekt

Was mich als QM-Profi stört:
- KI-Templates nicht verfügbar — genau die, die interessant wären (SOP, Risikomanagement)
- Keine Leistungsfilterung (AKI/pHKP erscheinen immer, verzerren Gaps)
- Wichtige Templates fehlen: Kontinenz, Ernährungs-Screening, Wundprotokoll, Kompetenzentwicklung
- Dokument-PDFs sind RC4-128-verschlüsselt — nicht weiterverarbeitbar, nicht druckbar ohne Reader
- Mappe ohne IK-Nummer/Anschrift ist beim MD nicht einreichbar
- Fachlich korrekte Normbezüge fehlen teilweise (QB5.1.2 ohne Expertenstandard-Auflistung)
- Keine Freigabe-/Versionierungs-Workflow erkennbar (released_at = null, kein Genehmigungsschritt)

**Zahlungsbereitschaft:**  
80 €/Monat für das aktuelle Produkt: **Nein.** Ein QM-Profi, der bereits ein QM-Handbuch hat, zahlt diesen Preis nur, wenn das Tool echten Arbeitsaufwand spart. Derzeit spart es die Vorlage-Suche (gut) und gibt eine strukturierte Gap-Übersicht (gut). Aber die Dokumente sind nicht sofort verwendbar (Entwürfe, keine Norm-Nachweise, KI nicht verfügbar) und die Mappe ist nicht einreichbar (fehlende Stammdaten).

**Für 30–40 €/Monat** wäre es akzeptabel als "strukturierter Werkzeugkasten, der mir 2–3 Stunden Vorarbeit spart". Bei 80 €/Monat erwarte ich fehlerfreie, sofort druckbare Dokumente mit korrekten Normzitaten.

---

## Top-3-Wünsche

### 1. Leistungsprofil-Filter beim Onboarding / im Assessment
Auswahl: "Bieten Sie AKI/pHKP an?" → QB3.2/QB3.3 nur dann im Readiness-Check. Aktuell erscheinen 15 D-Items als Gaps und verzerren das Bild. Für einen Standard-Dienst wäre das ein "21 statt 21 Gaps"-Problem weniger.

### 2. Org-Stammdaten (IK-Nummer, Anschrift, Bundesland) vor Mappe-Generierung erzwingen
Ein "Stammdaten prüfen"-Step nach Onboarding oder eine Validierung vor `POST /api/documents/mappe.pdf`, die auf fehlende Pflichtfelder hinweist. IK-Nummer und Anschrift sind beim MD-Prüfer auf dem ersten Blick sichtbar — Platzhalter dort disqualifizieren die Mappe sofort.

### 3. Dokument-Freigabe-Workflow + Normzitat-Vervollständigung
Ein einfacher Schritt "Entwurf → Geprüft → Freigegeben" mit Datum und Freigebendem. Erst freigegebene Dokumente sollten in die Mappe einfließen. Dazu: QB5.1.2-Template mit expliziter DNQP-Expertenstandard-Checkliste (7 Standards, jeweils Datum der Einführung, verantwortliche Person).

---

## Gesamturteil

**3/5**

QPR-2026 hat eine solide fachliche Grundlage (QPR-2026-konformer Katalog, korrekter Bewertungstyp je Item, gute Template-Bibliothek für QB5) und einen echten Produktkern (Gap-Analyse + Dokumentengeneration in Minuten). Für einen QM-Profi der Klasse Tobias Reuter fehlen jedoch mehrere Stufen zur Prüfungsfertigkeit: KI-Templates sind deaktiviert, PDFs sind verschlüsselt und fachlich nicht prüfbar, die Mappe fehlt IK-Nummer und Anschrift, und ein Freigabe-Workflow existiert nicht. Das Produkt ist derzeit ein nützlicher **Analyse- und Vorlagen-Starter**, aber noch kein **MD-fertiges Dokumentationssystem**.

---

## Kernfazit (3 Sätze)

QPR-2026 liefert einen QPR-konformen Readiness-Check und eine strukturell sinnvolle Template-Bibliothek, die einem QM-Beauftragten die erste Orientierung und mehrere Blankovorlagen in Minuten bereitstellt. Die entscheidenden Qualitätsmängel sind: KI-Templates nicht verfügbar, generierte PDFs RC4-verschlüsselt und inhaltlich nicht prüfbar, fehlende Org-Stammdaten (IK-Nummer) in der Mappe, kein Freigabe-Workflow und kein Leistungsfilter für AKI/pHKP, der die Gap-Auswertung erheblich verzerrt. Für 80 €/Monat empfiehlt Tobias Reuter das Tool erst ab der Version, die vollständige KI-SOPs, normkonforme Expertenstandard-Nachweise und eine einreichbare Mappe ohne Platzhalter liefert.
