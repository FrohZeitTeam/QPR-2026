# Persona-Test 01 — Sonnenhof Ambulante Pflege

**Testdatum:** 24.05.2026  
**Tester-Persona:** Petra Sonnberg, 58, Inhaberin (Teil 1a, ~8 MA, ländlich)  
**Assessment-ID:** 9 | **Public-Token:** `655c5cecc4524a83889b0c14c0dd8ac3`  
**QPR-Katalog-Version:** 2026.2 (valid_from 2026-07-01)

---

## Persona & Problem

Petra Sonnberg betreibt seit 14 Jahren den „Sonnenhof Ambulante Pflege" in einem ländlichen Kreis. Acht Mitarbeitende, ein bodenständiger Familiendienst, gute Pflegedokumentation im Alltag – aber keine QM-Systematik auf Papier. Petra hat von einer Kollegin gehört, dass beim MD öffentlich sichtbare C/D-Bewertungen drohen. Sie weiß nicht, was der Medizinische Dienst eigentlich sehen will, und hat Angst, dass ihr Dienst schlecht dasteht, obwohl die Pflege selbst gut ist. Sie braucht keinen Studiengang in Qualitätsmanagement – sie braucht ein einfaches „Wo stehe ich, was fehlt, und gib mir bitte den Zettel, den ich morgen beim MD vorlegen kann."

**Motivation:** Kein C/D bekommen. Zeigen, dass ihr kleiner Dienst gut arbeitet. Rechtssicherheit für sich und ihre Mitarbeiterinnen.

**Erwartung:** Einfache Sprache, klare Handlungsliste, fertige Dokumente zum Unterschreiben, kein Fachchinesisch.

---

## Onboarding

**Registrierung via API** (POST `/api/org/onboard`) funktioniert sofort, HTTP 200, Rückgabe: User-Objekt mit `id: 21`, `org_id: 20`, `role: inhaber`. Technisch sauber.

**Erster Eindruck (aus Petras Sicht, würde sie die Web-UI nutzen):** Nicht testbar über diese curl-Runde, da ausschließlich API. Die Datenlage lässt aber Schlüsse zu: Das System kennt sofort `pruefteil: "1a"` und lädt den richtigen Katalog. Das ist gut. Kein erkennbares Onboarding-Tutorial, kein Willkommenstext, keine „Was erwartet dich?"-Erklärung im API. Petra würde bei Erstaufruf einer Web-Oberfläche wahrscheinlich ohne Orientierung stehen.

**Fehlende Basisstammdaten:** IK-Nummer, Anschrift, Träger wurden nirgends abgefragt. In der generierten Mappe und allen Dokumenten steht daher „IK: —" und „Anschrift: —". Das ist ein kosmetisches Problem bei der MD-Vorlage – die Dokumente sehen unfertig aus, bevor Petra auch nur einen einzigen Inhalt bearbeitet hat.

**Fazit Onboarding:** Funktioniert, aber kein gedanklicher Einstieg für jemanden, der die QPR-Welt nicht kennt. Wo sind Erklärtexte wie „QB1 = das schaut der MD bei jedem Pflegekunden nach; QB5 = das schaut er bei deiner Einrichtung nach"?

---

## Readiness-Check — Erlebnis & konkrete Fragenkritik

### Erlebnis

Das Starten eines Assessments (POST `/api/readiness/assessments`) ist reibungslos. Der Katalog liefert 21 Aspekte mit 74 Items in 5 Qualitätsbereichen. Petra würde realistisch 45–90 Minuten für einen vollständigen Check brauchen.

Ich habe beantwortet: **QB1** vollständig (9 Items), **QB4** vollständig (6 Items), **QB5** vollständig (15 Items). QB2 und QB3 blieben offen (Petra hat keine Kunden mit Intensivpflege oder psychiatrischer KP, aber das konnte sie nicht sicher einschätzen ohne Hinweise).

**Positiv:** Das System nimmt ehrliche Antworten entgegen (viele „nein" bei QB5) ohne Absturz oder Fehlermeldung. Die Statuszuordnung ABCD/binaer/freitext je Aspekt ist fachlich korrekt.

### Konkrete Fragenkritik

**QB1.1.1** (`item_id: 161`): *„Wird bei der Informationssammlung strukturiert vorgegangen und schließt sich daran eine Planung an? Werden pflegerelevante Einschränkungen, Ressourcen und Fähigkeiten erfasst?"*  
→ **Doppelfrage.** Zwei Sachverhalte in einer Frage (Vorgehen + Erfassung). Für Petra unklar, ob sie beide Teile erfüllen muss für A, oder reicht einer. Für einen nicht-QM-affinen Nutzer: zu lang, zu abstrakt.

**QB1.2** (Risiken und Gefahren, item_ids 164–167): Vier separate Fragen zu einem Thema, das Petra als eine Handlung erlebt. Sie erkennt nicht sofort den Unterschied zwischen „Risiken erkannt" (164), „bei Planung berücksichtigt" (165), „hingewiesen" (166), „beraten" (167). Ohne Erklärtext wählt sie intuitiv immer A – das Ergebnis verfälscht das Assessment.

**QB5.1.3** (`item_id: 232`): *„Werden geeignete Maßnahmen zur Behebung identifizierter Qualitätsprobleme eingeleitet?"*  
→ **Zirkulärfrage:** Wenn man QB5.1.1 (Identifizierung) schon mit „nein" beantwortet hat, macht QB5.1.3 keinen Sinn mehr. Das System stellt sie trotzdem. Aus Petras Sicht: „Was soll ich da antworten – ich habe doch gerade gesagt, ich habe keinen Prozess?"

**QB5.1.4** (`item_id: 233`): `help_text` enthält explizit `[?] Wortlaut-Abweichung Quelle:` — ein **interner Redaktionshinweis** ist im Live-Katalog sichtbar. Das ist unprofessionell und verunsichert Petra.

**QB5.2.3** (`item_id: 237`): `help_text`: *„[?] Erläuterungstext zu dieser Frage fehlt im Quelltext."* — Ebenfalls ein **roher Platzhalter** im Produktiv-Katalog. Für Petra: Verwirrung.

**QB4-Bereich:** Status „freitext" bedeutet in der API `erfuellt`/`entfaellt` als Statuswerte – das ist fachlich korrekt (QB4 ist beratungsorientiert ohne Bewertung), aber für einen Nutzer mit Web-UI völlig unklar, was der Unterschied zu QB1-QB3 ist. Eine Erklärung fehlt.

**`negative_folgen`-Feld:** Die API erwartet einen Boolean. Im Test zunächst Text übergeben → Fehler. Für einen API-Nutzer irreführend benannt (klingt wie ein Freitext-Kommentarfeld). In der UI wahrscheinlich eine Checkbox – aber wie heißt die? „Negative Folgen eingetreten?" – Das beeinflusst die Risikobewertung erheblich und braucht einen Erklärtext.

**Antwortmöglichkeiten (ABCD):**  
A/B/C/D ohne Ankerbeschreibungen im Assessment-Interface (die Erklärungen stehen im `help_text`, aber nicht bei den Antwortoptionen selbst). Petra weiß nicht: „Ist B schon gut oder noch okay?" – Die ABCD-Skala der QPR ist nicht intuitiv (A=optimal, D=gravierend mangelhaft), das steht nirgends erklärt.

**Positiv bei den Fragen:**  
- `evidence_hint` (welche Belege der MD prüft) ist ein sehr wertvoller Hinweis für Petra – sie kann damit checken, ob sie die richtigen Unterlagen hat.
- Der Katalog deckt die QPR 2026 korrekt ab (QB1–QB5, Teil 1a).

---

## Dokumente generieren — welche, Inhaltsurteil

### Erzeugte Dokumente

| Doc-ID | Template | Für Lücke | Seiten | Größe |
|--------|----------|-----------|--------|-------|
| 42 | `qm_handbuch` | QB5.1.1 (`answer_id: 88`) | 4 | 36 KB |
| 45 | `hygieneplan` | QB5.2.1 (`answer_id: 111`) | 3 | 29 KB |
| 46 | `desinfektionsplan` | QB5.2.2 (`answer_id: 114`) | 5 | 38 KB |
| 48 | `qualifikationsmatrix` | QB5.3.1 (`answer_id: 138`) | 3 | 31 KB |

**Verfahrensanweisung (SOP) via Template `verfahrensanweisung_sop`**: Fehlgeschlagen. API-Response: *„Diese Vorlage wird KI-gestützt erstellt und ist derzeit nicht verfügbar."* — Für Petra der wichtigste fehlende Dokumenttyp (z. B. SOP Beschwerdemanagement, SOP Sturzprophylaxe).

---

### Inhaltsurteil

**QM-Handbuch (doc_id 42) — HYBRID-Template:**

*Was drin ist:* Dokumentenlenkung, Einleitung mit §§ 112/113/114 SGB XI, Geltungsbereich, Leitbild-Platzhalter, Organisationsübersicht-Platzhalter, QB-Übersicht, Kernprozessliste (6 Punkte), Dokumentenlenkungskapitel, mitgeltende Dokumente, Änderungshistorie.

*Urteil:* **Solide Rahmenstruktur, aber mit gravierenden Lücken.** Kapitel 2 (Leitbild) und Kapitel 3 (Organisationsbeschreibung) sowie Kapitel 8 (Managementbewertung) enthalten nur `[KI-Abschnitt nicht verfügbar — bitte ergänzen]`. Das HYBRID-Versprechen (KI-generiertes Leitbild) funktioniert im Test **nicht**. Für Petra ist das enttäuschend: Sie hat erwartet, dass zumindest ein Vorschlagstext generiert wird, den sie anpassen kann. Stattdessen bekommt sie Platzhalter-Lücken. Alle Namen, IK-Nummern, Adressen sind „— (einzutragen)". 

Positiv: Die Dokumentenlenkungstabelle, der QPR-Prüfungskontext-Hinweis und die Änderungshistorie sind professionell. Die Kernprozessliste ist treffend für einen ambulanten Dienst. Der ENTWURF-Wasserzeichen-Hinweis ist rechtlich sinnvoll.

*Aus Petras Sicht:* „Schön formatiert, aber ich muss alles noch selbst reinschreiben. Das Leitbild war das, wofür ich gezahlt hätte."

---

**Hygieneplan (doc_id 45) — TEMPLATE:**

*Was drin ist:* Rechtsbezug § 36 IfSG, Geltungsbereich, Verantwortlichkeiten, WHO-5-Momente der Händehygiene, PSA-Regelung, Aufbereitung/Behandlungspflege inkl. KRINKO-Verweis, MRE-Hinweis, mitgeltende Dokumente.

*Urteil:* **Gutes Grundgerüst, fachlich korrekt, aber zu knapp für den MD.** 3 Seiten für einen Hygieneplan sind für Teil 1a grenzwertig. Fehlend: Raumhygieneplan-Abschnitt (steht als „Prüferfordernis" ohne Inhalt), MRE-spezifische Maßnahmen (nur Verweis), keine Schulungsanforderungen für Mitarbeitende. Der Hinweis auf KRINKO ist richtig, aber Petra weiß nicht, wo sie die aktuelle KRINKO-Empfehlung findet – ein Link oder QR-Code wäre hilfreich.

Positiv: Die 5-Momente-Liste ist verständlich und direkt verwendbar. Der Abschnitt PSA ist klar. Übersetzt in Alltagssprache für Petras Team.

*Aus Petras Sicht:* „Das kann ich meinen Mitarbeiterinnen zeigen und sagen: So machen wir das. Das ist gut."

---

**Desinfektions- und Reinigungsplan (doc_id 46) — TEMPLATE:**

*Was drin ist:* Händedesinfektion (Tabelle mit Indikation, Mittel-Platzhalter, Konzentration, Einwirkzeit, Häufigkeit), Flächendesinfektion (Tabelle mit 6 Objekttypen), Instrumentendesinfektion/Aufbereitung, Entsorgungsregeln (inkl. Stichschutzbehälter), Desinfektionsmittelregister-Tabelle (mit Checkboxen), Verantwortlichkeitsmatrix.

*Urteil:* **Das stärkste der vier Dokumente.** Die Tabellenstruktur ist praxisnah. Entsorgungsregeln für Kanülen, Lanzetten, Infektionsabfälle sind korrekt und vollständig. Einmalverwendung für Injektionsbesteck korrekt.

Kritik: Alle Mittel-Felder lauten „VAH-gelistetes HD-Mittel (einzutragen)" – keine Beispiel-Produktnamen. Für Petra wäre es sehr hilfreich, wenn 2–3 gängige Produkte als Vorlage eingetragen wären, die sie nur noch mit den konkreten Mitteln ihrer Einrichtung überschreibt. Die Tabelle für Flächendesinfektion hat Darstellungsprobleme (Spalten-Cutoffs im Spotlight-Extrakt sichtbar – wahrscheinlich mehrspaltige PDF-Tabellen, die in schmalem Rahmen gerendert werden).

*Aus Petras Sicht:* „Das ist fast vollständig – ich muss nur noch die Produktnamen reinschreiben und kann es abheften."

---

**Qualifikationsmatrix (doc_id 48) — TEMPLATE:**

*Was drin ist:* Zweck/Prüfbezug (QB5.3, §§ 71/113 SGB XI), Mitarbeitertabelle (Planstellen-Zeilen ohne Namen), Pflichtqualifikations-Nachweis-Checkliste (5 Punkte), Vertretungsregelung PDL.

*Urteil:* **Konzeptionell sinnvoll, praktisch zu leer.** Die Matrix hat nur 3 vorgefertigte Zeilen (PDL, Pflegefachkraft, Pflegehilfskraft) – Petra hat 8 Mitarbeitende. Sie muss manuell 5 Zeilen ergänzen. Ein Hinweis „weitere Stellen einzutragen" ist vorhanden, aber kein DOCX-Download zum einfachen Bearbeiten (lt. Katalog `"docx": false` für alle Templates). Das ist ein echtes Problem: Die Qualifikationsmatrix ist eines der wenigen Dokumente, die Petra tatsächlich mit echten Namen und Daten befüllen muss – das geht nicht in einem nicht bearbeitbaren PDF.

Positiv: Die Pflichtnachweis-Checkliste (Hygieneunterweisung jährlich, Erste Hilfe, Datenschutz, Gewaltprävention) ist vollständig und prüfungsrelevant.

*Aus Petras Sicht:* „Ich brauche das in Word. Wie soll ich das mit acht Leuten in ein PDF schreiben?"

---

## Mappe & PDF-Qualität

**Gesamtmappe** (POST `/api/documents/mappe.pdf`): 148 KB, 17 Seiten, nicht verschlüsselt (im Gegensatz zu Einzeldokumenten).

**Aufbau der Mappe:**
1. Deckblatt (Einrichtungsname, IK: [bitte eintragen], Anschrift: [bitte eintragen], Prüfteil 1a, Datum)
2. ENTWURF-Hinweis (korrekt und wichtig)
3. Inhaltsverzeichnis gegliedert nach QB1–QB5
4. Offene-Punkte-Checkliste (sehr nützlich: listet fehlende Nachweise pro QB)
5. Einzeldokumente (QB5): Qualifikationsmatrix, Desinfektionsplan, Hygieneplan, QM-Handbuch

**Was fehlt in der Mappe:**
- QB1–QB4: „Noch keine Dokumente vorhanden — bitte ergänzen" – leer, weil für diese Bereiche keine Templates generiert wurden (bzw. kein Template verfügbar ist)
- Der Readiness-Report selbst ist **nicht** in der Mappe enthalten – das wäre aber aus Prüferperspektive wertvoll (Eigeneinschätzung)
- IK-Nummer und Anschrift sind leer

**PDF-Qualität (technisch):**
- Einzeldokumente: verschlüsselt (PDF /Encrypt vorhanden, pypdf-erzeugt, V2/R3), 128-bit-RC4 mit user-password. Können von Petra mit dem von QPR-2026 gewählten Passwort geöffnet werden – aber Spotlight/mdimport erkennt den Text (4 Seiten je ~3.000–4.500 Zeichen). 
- Mappe: nicht verschlüsselt, ReportLab-generiert, 17 Seiten. 
- Schrift: Helvetica (Einzeldokumente), ebenfalls Helvetica (Mappe). Sauber, gut lesbar.
- Format: DIN A4, korrekte MediaBox (595×842).
- ENTWURF-Wasserzeichen: textuell (nicht als diagonales Bild) – sichtbar im Fließtext. Für Petra: verständlich, aber optisch etwas unruhig.
- Produktionsgeber: `pypdf` (Einzeldocs) vs. `ReportLab` (Mappe/Report) – zwei verschiedene PDF-Renderer. Das führt zu leicht unterschiedlichem Erscheinungsbild.

**Readiness-Report (GET `/api/readiness/assessments/{ref}/report.pdf`):**
- 18 KB, 8 Seiten, ReportLab, **nicht** verschlüsselt.
- Deckblatt mit Einrichtungsname, Prüfteil, Datum – korrekt.
- Je QB eine Seite: QB1 (4×A · 5×B, kritischster: B), QB2 (35× offen), QB3 (19× offen), QB4 (6× erfüllt), QB5 (7× ja · 8× nein, kritischster: nein).
- Letzte Seite: Lückenliste mit 62 offenen Punkten, nach QB sortiert.
- **Urteil:** Klar und übersichtlich. Die Farbkodierung (Orange für B, Rot für nein) ist aus dem PDF-Stream erkennbar. Für Petra ist das Ampel-Prinzip verständlich.
- **Fehlt:** Keine Zusammenfassung „Was bedeutet das für mich konkret?" – kein Satz wie „QB5 zeigt 8 Lücken, die vor der Prüfung geschlossen werden müssen." Der Bericht listet nur, sagt nicht was zu tun ist.

---

## Zufriedenheit & Zahlungsbereitschaft

### Würde Petra 80 €/Monat zahlen?

**Spontanreaktion:** Nein – nicht sofort, nicht ohne weitere Erklärung.

**Nach gründlicher Nutzung:** Vielleicht – aber nur mit folgenden Bedingungen:

| Was hilft | Was fehlt / frustriert |
|-----------|----------------------|
| Hygieneplan und Desinfektionsplan sind echte Arbeitserleichterungen – das würde Petra Stunden bei einer Beraterrechnung sparen | IK-Nummer und Anschrift nicht eingebbar → alle Dokumente sofort unfertig |
| Qualifikationsmatrix zeigt Petra genau, welche Nachweise sie braucht | KEIN DOCX-Export → Qualifikationsmatrix nicht praktisch ausfüllbar |
| Lückenliste macht klar: QB5 ist Petras Hauptproblem | SOP/Verfahrensanweisung (KI-generiert) nicht verfügbar → wichtigstes fehlendes Dokument |
| Readiness-Report ist übersichtlich | KI-Abschnitte im QM-Handbuch (Leitbild, Organisationsbeschreibung) sind leer – der Kernnutzen des HYBRID-Templates fehlt |
| Technisch zuverlässig, keine Abstürze | Zwei `[?]`-Redaktionshinweise im Live-Katalog (QB5.1.4, QB5.2.3) – unprofessionell |
| Mappe als Ein-Klick-PDF ist wertvoll | QB1–QB4-Dokumente fehlen komplett in der Mappe |
| Prüfbezug in jedem Dokument erklärt (welcher Aspekt, welches Kriterium) | Keine geführte Erklärung: Was ist A/B/C/D? Was bedeutet eine Lücke für meine Note? |
| ENTWURF-Schutz verhindert unbeabsichtigte Einreichung | Onboarding ohne Tutorial, ohne Hinweis was als nächstes zu tun ist |

**Preisbereitschaft:** 40–50 €/Monat würde Petra mit Überzeugung zahlen. Bei 80 €/Monat braucht sie sichtbar mehr: funktionsfähige KI-Texte, DOCX-Export, SOP-Generator, und eine klare Ampel-Gesamtnote mit Aktionsplan-Kurzfassung.

---

## Top-3-Wünsche

**1. Einfache Sprache & Gesamtampel mit Aktionsplan (keine Detailliste)**  
Petra will nicht 62 offene Punkte sehen. Sie will: „Dein wichtigstes Problem ist QB5 (Hygiene/QM): 3 Dokumente fehlen. Klicke hier, um sie zu erstellen. Danach bist du für die Prüfung besser aufgestellt." Ein Ampel-Balken (Rot/Gelb/Grün) pro QB mit ein oder zwei Sätzen Handlungsempfehlung – nicht eine mehrseitige Lückenliste.

**2. DOCX/Ausfüllbares PDF für personalisierbare Dokumente**  
Die Qualifikationsmatrix und das QM-Handbuch müssen ausfüllbar sein. Ein nicht bearbeitbares PDF mit 8 leeren Mitarbeiterzeilen ist für Petra wertlos. Entweder DOCX-Export oder ein Web-Formular im Tool, das die Daten direkt in das generierte Dokument einbettet.

**3. SOP-Generator muss funktionieren + KI-Leitbild im QM-Handbuch**  
Das sind die zwei zentralen Versprechen des Systems, die im Test nicht erfüllt wurden. Die Verfahrensanweisung (SOP) für Beschwerdemanagement, Medikamentenvergabe oder Sturzprophylaxe wäre für Petra die wertvollste Einzelfunktion – gerade weil sie keine Vorlage hat. Und das Leitbild im QM-Handbuch sollte von der KI vorausgefüllt werden (zumindest ein neutraler Mustertext), damit Petra nicht vor einer leeren Seite sitzt.

---

## Gesamturteil

**3 / 5**

Das System tut was es soll: Es fragt den richtigen Katalog ab, identifiziert echte Lücken (QB5.1.1–QB5.2.4 korrekt als kritisch markiert), generiert vier brauchbare Dokumente und bündelt sie in einer Mappe. Der Readiness-Report ist klar. Die Dokumente sind fachlich korrekt und KRINKO/IfSG-konform.

Aber der Abstand zwischen Versprechen und Lieferung ist zu groß für 80 €/Monat:
- Das HYBRID-Template liefert keine KI-Texte (Leitbild, Organisationsbeschreibung, Managementbewertung alle leer).
- Der SOP-Generator ist nicht verfügbar – ausgerechnet das Dokument, das Petra am dringendsten braucht.
- DOCX-Export fehlt für alle Templates – Dokumente sind nicht praktisch befüllbar.
- Zwei Platzhalter-Fehler im Live-Katalog wirken unprofessionell.
- Die Erfahrung ist zu technisch für eine Nicht-Digitalisierte: keine Tour, keine Erklärung was A/B/C/D bedeutet, kein Gesamturteil in Alltagssprache.

Wenn die drei Top-Wünsche erfüllt würden, wäre dieses Tool für Petra ein klares Ja bei 59–79 €/Monat.

---

## Kernfazit (3 Sätze)

QPR-2026 liefert einen fachlich korrekten Readiness-Check und vier ordentlich strukturierte Dokument-Grundgerüste, die einer kleinen Einrichtung ohne QM-Handbuch einen echten Vorsprung geben – aber der KI-Mehrwert fehlt dort, wo er am meisten gebraucht wird (Leitbild, SOP-Generator). Die Nutzung ist zu technisch und zu wenig geführt für eine 58-jährige Inhaberin ohne Digitalkompetenz: keine Erklärung der ABCD-Skala, keine Gesamtampel, keine Aktionsplan-Kurzfassung. Für 80 €/Monat fehlen DOCX-Export, funktionierende KI-Abschnitte und ein verständlicher Onboarding-Flow – bei 50 €/Monat wäre es eine klare Empfehlung.
