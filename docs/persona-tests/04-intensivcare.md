# Persona-Test 04 — Markus Feld / IntensivCare24

**Durchgeführt:** 2026-05-24  
**Testkonto:** p04.intensivcare@qpr-test.de · Org-ID 23 · Assessment-ID 12 · Token d3a24f84…  
**Schwerpunkt:** Außerklinische Intensivpflege (AKI, § 37c SGB V), QB3.2

---

## Persona & Problem

Markus Feld, 47, leitet IntensivCare24, einen hochspezialisierten ambulanten Pflegedienst mit ~50 Mitarbeitenden, der ausschließlich außerklinische Intensivpflege erbringt: invasiv beatmete Patientinnen in Beatmungs-WGs und 1:1-Versorgung, Trachealkanülenmanagement, Weaningbegleitung. Sein zentrales Problem mit generischen QM-Tools ist immer dasselbe: Die Prüflogik orientiert sich an allgemeiner ambulanter Pflege. Beatmungsparameter, Weaningpotenzial, Gerätemanagement nach MPBetreibV, Notfallszenarien bei Atemwegsverlust — all das fehlt oder wird in einen generischen „Pflegeplanung"-Container gepresst.

**Kernfrage:** Bildet QPR-2026 die regulatorische Realität einer AKI nach § 37c SGB V so ab, dass Markus damit in einer echten MDK/MDS-Prüfung bestehen kann — und dass sein QM-System nicht nur auf dem Papier existiert?

---

## Onboarding

**Ablauf:** Reibungslos. POST `/api/org/onboard` mit Pruefteil `1a` — Antwort in unter 1 Sekunde, User-ID 24, Org-ID 23.

**Bewertung:** Der Onboarding-Endpoint fragt weder nach dem spezifischen Versorgungsschwerpunkt (AKI vs. Standard-HKP vs. pHKP) noch nach der Zulassung nach § 132l SGB V. Ein AKI-Dienst und ein Blutdruck-Messungen-Dienst landen im selben Pruefteil 1a. Das ist technisch korrekt (der QPR prüft 1a für alle), aber es fehlt jeder Onboarding-Hinweis, dass QB3.2 nur für AKI-Betreiber relevant ist und QB3.3 übersprungen werden kann. Ein wenig Kontextsensitivität beim Setup würde das Erstgefühl erheblich verbessern.

---

## Readiness-Check

### QB3.2 — Außerklinische Intensivpflege (8 Items)

| Item | Code | Meine Bewertung | Kurzbegründung |
|------|------|-----------------|----------------|
| QB3.2.1 | Aufnahme/Übernahme | **B** | Beatmungsparameter erfasst, Weaningpotenzial nicht immer systematisch |
| QB3.2.2 | Gefährdungen/Notfall | **C** | Notfallpläne existieren, aber nicht für alle Wohnformen aktualisiert |
| QB3.2.3 | Verordnungsgemäße AKI | **B** | Therapieziele aus Verordnung, Weaning-Doku lückenhaft |
| QB3.2.4 | Arzt-Kommunikation | **B** | Läuft, nicht immer dokumentiert |
| QB3.2.5 | § 132l-Vertrag | **A** | Vollständig erfüllt |
| QB3.2.6 | Aktueller Wissensstand | **B** | Tracheostoma ok, Weaning-Protokoll fehlt |
| QB3.2.7 | Angehörigen-Schulung | **C** | Mündlich, keine schriftlichen Nachweise |
| QB3.2.8 | Bedarfsgerechtigkeit | **B** | Passt zum Bedarf |

**Fachliche Beurteilung des QB3.2-Katalogs:**

Positiv: QB3.2 existiert als eigenständige Prüfdimension — das ist keine Selbstverständlichkeit und hebt QPR-2026 von generischen QM-Tools ab. Die 8 Items decken die regulatorischen Kernpunkte ab: § 37c SGB V, Weaningpotenzial-Erhebung (QB3.2.1-Hilfetext), Gerätemanagement (QB3.2.6-Hilfetext mit konkreter Liste: Tracheostoma, Sekret-/Dysphagie, NIV-Maske, MPBetreibV), Notfallvorbereitung.

Kritik:
- **QB3.2.2** nennt im Hilfetext „Erschöpfung beim Weaning" als C-Trigger — fachlich korrekt, aber für einen Beatmungsdienst zu generisch. Ein Beatmungsversagen ist kein normaler Sturz. Die Prüffrage bleibt auf einem Abstraktionsniveau, das die Akutgefahr nicht widerspiegelt.
- **QB3.2.6** ist der fachlich reichhaltigste Item (Hilfetext listet 10 Bereiche). In der Praxis ist das eine Prüffrage, auf die ich 6 verschiedene SOPs legen muss — das Item müsste für AKI mindestens in 2–3 Unteraspekte aufgeteilt sein (Gerätemanagement / Vitalüberwachung / Notfallkompetenz).
- **QB3.2.8** (Bedarfsgerechtigkeit) fehlt im Hilfetext jede Spezifizierung für AKI. Was bedeutet „bedarfsgerecht" bei einem beatmeten Patienten? Ist es die Eins-zu-eins-Quote? Die Qualifikationsstufe? Dieser Item ist für AKI-Dienste faktisch nichtssagend.
- **Fehlendes Item:** Es gibt keine Prüffrage zur **Qualifikation der eingesetzten Pflegekräfte** spezifisch für AKI (Fachweiterbildung Intensivpflege, Beatmungsschein). QB3.2.6-Hilfetext erwähnt zwar „C: fehlende Qualifikation" — aber das ist kein eigener Item. Im echten MDK/MDS-Audit ist die Qualifikationsprüfung für AKI ein eigenständiger Prüfpunkt.

**Gaps:** 2 C-Bewertungen (QB3.2.2, QB3.2.7) + QB3.3 (pHKP) wurde nicht bearbeitet, da nicht relevant.

**Gap-Erkennung:** Korrekt identifiziert. Die Gap-API liefert sauber die offenen C-Items zurück.

---

## AKI-Dokumente — Harte Fachkritik

### Template-IDs und Zuordnung

| Template-ID | Titel | Zugeordnet zu | Status generiert |
|-------------|-------|---------------|------------------|
| `aki_aufnahmedokumentation` | AKI-Aufnahmedokumentation | QB3.2.1 (answer_id=87) | Doc-ID 27 |
| `aki_risikoplan` | AKI-Risiko- und Notfallplan | QB3.2.2 (answer_id=94) | Doc-ID 28 |
| `aki_angehoerigen_schulungsnachweis` | AKI-Angehörigen-Schulungsnachweis | QB3.2.7 (answer_id=120) | Doc-ID 29 |

---

### AKI-Aufnahmedokumentation (`aki_aufnahmedokumentation`)

**Was drin ist:**
- Beatmungsform (invasiv / nicht-invasiv / Tracheostoma — als Checkbox)
- Beatmungsparameter (Modus, Werte) — Freitextzeile
- Weaningpotenzial erhoben am / Ergebnis — Freitextzeile
- Behandelnde Ärztin / Klinik
- Hilfsmittel / Medizingeräte inkl. Notfallgerät
- Notfallkontakte (Arzt, Klinik, Gerätedienst)
- Pflichthinweis: „AKI erfordert besondere Qualifikation … Potenzialerhebung zur Beatmungsentwöhnung ist Pflicht"
- Normverweise: § 37c SGB V, AKI-Richtlinie G-BA, § 132l SGB V

**Fachkritik:**

Brauchbar als erste Struktur — aber für einen echten AKI-Dienst deutlich zu dünn. Konkrete Mängel:

1. **Beatmungsparameter zu grob.** Ein Freitextfeld für „Modus, Werte" reicht nicht. In der Praxis brauche ich strukturierte Felder: IPAP/EPAP bei NIV, FiO2, PEEP, Tidalvolumen, AF-Backup, Alarmschwellen. Ein Prüfer erwartet, diese Werte aus dem Aufnahmedokument ablesen zu können. Ein generisches Freitextfeld ist Prüfungsrisiko.

2. **Weaningpotenzial — „erhoben am / Ergebnis" ist minimal.** Die AKI-Richtlinie fordert eine strukturierte Einschätzung des Entwöhnungspotenzials. Mindestens: erhoben durch wen? Welches Assessmentverfahren (SBT, T-Stück-Versuch, RSBI)? Nächste Überprüfung geplant für? Das Dokument deckt das nicht ab.

3. **Tracheostoma-Spezifika fehlen.** Kanülentyp, Kanülengröße, innere Kanüle, letzter Wechsel, Cuff-Druck-Monitoring — nirgends. Für einen Prüfer, der Tracheostomapflege nach QB3.2.6 prüft, ist ein Aufnahmedokument ohne Kanülendaten wertlos.

4. **Keine Versorgungsform-Angabe.** Beatmungs-WG oder 1:1? Das ist für die Personalausstattungs- und Qualifikationsdokumentation entscheidend.

5. **Positiv:** Der normative Pflichthinweis auf das Weaningpotenzial ist korrekt und hilfreich. Der Verweis auf § 132l ist sinnvoll.

**Urteil:** 3/10 für einen AKI-Spezialisten. Als Checkliste-Erinnerung nutzbar; als Prüfungsdokument nicht ausreichend.

---

### AKI-Risiko- und Notfallplan (`aki_risikoplan`)

**Was drin ist:**
- 5 vordefinierte Notfallszenarien:
  - Ausfall des Beatmungsgeräts
  - Stromausfall (Akkulaufzeit, Notstrom)
  - Verlegung / Notfall Trachealkanüle
  - Sekretverhalt / Absaugnotfall
  - Weaning-/Entwöhnungskrise
- Spalten: Szenario | Sofortmaßnahme | Verantwortlich / Notruf
- 1 Freifeld für weiteres Szenario
- Hinweis: „Notrufnummern … gut sichtbar bei der versorgten Person hinterlegen"
- Normverweis: § 37c SGB V, AKI-Richtlinie G-BA

**Fachkritik:**

Die 5 Szenarien sind thematisch richtig gewählt — das zeigt, dass jemand im Entwicklerteam die AKI kennt oder sich gut eingelesen hat. Das ist für ein generisches Tool bemerkenswert.

Trotzdem erhebliche Lücken:

1. **Keine Sofortmaßnahmen vorausgefüllt.** Alles sind Platzhalter. Für einen Prüfer, der das Dokument beim Hausbesuch sieht, ist ein leeres Tabellen-Dokument kein Nachweis. QPR-2026 hätte zumindest exemplarische Sofortmaßnahmen vorbefüllen können (z.B. „Ambubeutel-Beatmung einleiten, Notruf 112, Gerätedienst-Notfallnummer XX"), die der Dienst dann anpasst. So muss Markus alles selbst schreiben — wozu braucht er dann das Tool?

2. **Stromausfall fehlt die Akkulaufzeit-Angabe.** Das ist keine Sofortmaßnahme, das ist ein technisches Datum, das ins Dokument gehört: „Gerät Typ X, Akkulaufzeit Y Stunden, Notstromkontakt Z." Kein Freifeld dafür vorgesehen.

3. **Fehlende Szenarien für AKI-Realität:**
   - Accidental Extubation / ungeplante Dekanülierung (häufigster AKI-Notfall!)
   - Beatmungsalarm bei Obstruktion (Sekret, Tube-Kinking)
   - Hypoxämie-Eskalation
   - Bewusstseinstrübung / neurologisches Ereignis
   - Geräteausfall in Nachtschicht (Alleinversorgung)

4. **Weaning-Krise als Notfallszenario ist fachlich grenzwertig.** Weaning ist kein akuter Notfall, sondern ein Prozess. Das Szenario sollte präziser heißen: „Weaningversuch-Abbruch / akute Erschöpfung" mit definierten Abbruchkriterien (SpO2 < 90%, AF > 35/min, pCO2-Anstieg).

5. **Positiv:** Die Struktur (Szenario | Maßnahme | Verantwortlich) ist praxistauglich und prüfungssicher. Das Dokument ist in 15 Minuten ausfüllbar, wenn man die Maßnahmen kennt.

**Urteil:** 5/10. Strukturell solide, inhaltlich noch zu leer und mit zu wenigen Szenarien für einen echten Beatmungsdienst.

---

### AKI-Angehörigen-Schulungsnachweis (`aki_angehoerigen_schulungsnachweis`)

**Was drin ist:**
- 7 Schulungszeilen: Datum | Schulungsthema (Gerät/Notfall) | Geschulte Person | durch (MA) | verstanden/Hdz.
- Hinweis: „Typische Themen: Absauggerät, Beatmungsgerät, Notfallhandgriffe, Alarmreaktion, Kontaktwege"
- Normverweis: § 37c SGB V, AKI-Richtlinie G-BA

**Fachkritik:**

Das ist das schwächste der drei AKI-Dokumente — und gleichzeitig das, das am häufigsten bei MDK-Prüfungen bemängelt wird.

1. **Kein strukturiertes Schulungscurriculum.** Ein Schulungsnachweis ohne definierten Lernzielkatalog ist für einen MDK-Prüfer wertlos. Was muss ein Angehöriger nach einer Schulung können? Das Dokument enthält keine Vorgaben. Die Hinweisbox nennt „typische Themen", aber das ist kein anerkanntes Curriculum.

2. **Fehlende Wiederholungsintervalle.** AKI-Angehörige müssen i.d.R. jährlich nachgeschult werden (Gerätehersteller-Anforderungen, MPBetreibV). Kein Feld für „nächste Schulung fällig am."

3. **Keine Kompetenzbewertung.** „Verstanden / Hdz." ist zu binär. In der Realität brauche ich: Was wurde geprüft? Praktische Demonstration (Absaugung, Trachealkanülenwechsel)? Teorietest? Ein Häkchen bei „verstanden" übersteht keine externe Prüfung.

4. **Geräte-Modell fehlt.** Der Schulungsnachweis dokumentiert nicht, auf welchem konkreten Gerät (Typ, Seriennummer) die Schulung stattfand. Bei MPBetreibV-Nachweisen ist das relevant.

5. **Positiv:** Die 7-Zeilen-Struktur ist für den Alltag handhabbar. Die Normreferenz (§ 37c) ist korrekt.

**Urteil:** 3/10 für AKI-Spezialisten. Als Grundstruktur vorhanden, für eine echte MDK-Prüfung im Intensivbereich nicht ausreichend.

---

### Fehlendes: Was es nicht gibt

Für IntensivCare24 fehlen folgende Templates vollständig, die in der täglichen AKI-Arbeit zwingend sind:

| Fehlendes Template | Warum relevant | QB-Bezug |
|--------------------|---------------|---------|
| Beatmungsparameter-Verlaufsprotokoll (strukturiert) | Vitalparameter, Beatmungsmodus, Alarmschwellen — täglich | QB3.2.3 / QB3.2.6 |
| Trachealkanülen-Management-SOP | Wechselintervalle, Cuff-Druck, Dekanülierungsprotokoll | QB3.2.6 |
| Weaningprotokoll (Entwöhnungsplan) | SBT, Abbruchkriterien, Verlauf der Entwöhnungsversuche | QB3.2.1 / QB3.2.3 |
| Medizinprodukte-Bestandsliste / MPBetreibV-Nachweis | Gerätewartung, UVV-Prüfung, Einweisungsnachweise | QB3.2.6 |
| 1:1-Versorgungsnachweis | Dokumentation der Eins-zu-eins-Quote je Patient | QB3.2.8 |
| NIV-Masken-/Interface-Protokoll | Maske, Druck, Leckage, Hautschutz | QB3.2.6 |

---

## Mappe & PDF-Qualität

**Mappe (11 Seiten, 97 KB):**
Die Mappe generiert sich sauber mit Inhaltsverzeichnis und QB-Struktur. Die 3 AKI-Entwurfsdokumente erscheinen korrekt unter „QB3 — Ärztlich verordnete Maßnahmen". Das Inhaltsverzeichnis weist darauf hin, dass QB1, QB2 und QB4/5 noch keine Dokumente enthalten — korrekt, da Markus nur QB3.2 bearbeitet hat.

**Schwäche der Mappe:** Für IntensivCare24 ist eine Prüfungsmappe ohne die fehlenden AKI-Kernpapiere (Beatmungsprotokoll, Weaningplan, MPBetreibV) keine vollständige Prüfungsvorbereitung. Die Mappe zeigt den Ist-Stand — aber der Ist-Stand einer AKI-Prüfung verlangt mehr als 3 Blanko-Formulare.

**PDF-Qualität (Layout):** Professionell. QPR-2026-Header, Org-Name, Dokument-ID, Versionsnummer, Entwurf-Banner (orange), Dokumentenlenkungstabelle mit Status, Gültigkeitsdaten und Unterschriftsfeldern — das entspricht dem DIN-Standard für gelenkte Dokumente. Für MDK-Prüfer sieht das seriös aus.

**Report-PDF (9 Seiten, 19 KB):** Technisch komprimiert (komprimierter ASCII85-Stream), nicht mit Standard-Tools lesbar ohne Poppler. Inhaltlich konnte nur via qlmanage-Thumbnail die erste Seite begutachtet werden — sie zeigt die korrekte QB-Gliederung. Der Report selbst dokumentiert sauber die C-Gaps (QB3.2.2, QB3.2.7).

---

## Zufriedenheit & Zahlungsbereitschaft

**Als Markus Feld, ehrlich:**

QPR-2026 ist das erste Tool, das überhaupt einen QB3.2-AKI-Block hat. Allein dafür vergebe ich Bonus-Punkte gegenüber dem Wettbewerb (DMRZ, Medifox-Prüfungsassistent — die haben alle nichts Spezifisches für § 37c). Der Ansatz ist richtig. Die Umsetzung ist — gemessen an meinen Anforderungen — noch Grundschule.

**80 Euro pro Monat für IntensivCare24?**

Nein, noch nicht. Begründung:
- Die 3 AKI-Templates sind zu dünn für eine ernsthafte Prüfungsvorbereitung. Ich würde die Dokumente generieren, sie ansehen und dann feststellen, dass ich 80% der fachlichen Inhalte noch selbst eintragen muss.
- Fehlende Schlüsseldokumente (Beatmungsprotokoll, Weaning, MPBetreibV) sind für einen AKI-Dienst nicht optional.
- **Bei 50 Euro/Monat oder einer AKI-Spezialist-Erweiterung für +15 Euro:** Ja. Der regulatorische Rahmen (QB3.2-Struktur, Normreferenzen) rechtfertigt einen Grundpreis.

**Was bleibt:** Ich würde es weiter beobachten und nach dem nächsten Update-Zyklus erneut testen.

---

## Top-3-Wünsche

1. **Beatmungsparameter-Verlaufsprotokoll** — strukturiertes Tagesprotokoll mit IPAP/EPAP, FiO2, Tidalvolumen, SpO2-Zielkorridor, AF-Backup und Alarmprotokoll. Das ist das meistgeprüfte Dokument in einer AKI-Inspektion und aktuell in QPR-2026 nicht vorhanden.

2. **Weaningprotokoll mit Abbruchkriterien** — ein strukturierter Entwöhnungsplan mit SBT-Protokollfeldern (Dauer, SpO2, AF, Dyspnoe-Score), definierten Abbruchkriterien und Verlaufsdokumentation. Ohne dieses Dokument ist QB3.2.1 und QB3.2.3 in einer Prüfung nicht vollständig belegbar.

3. **Angehörigen-Schulungsnachweis mit Lernzielkatalog und Kompetenznachweis** — nicht nur „Datum + Thema + Häkchen", sondern ein nach Gerätetyp vorstrukturiertes Schulungsraster mit praktischer Prüfungskomponente (z.B. Checkliste: Absaugen demonstriert Ja/Nein), Wiederholungsintervall und Gerätebezug (Typ/Seriennummer).

---

## Gesamturteil

**3/5**

QPR-2026 ist strukturell auf dem richtigen Weg: QB3.2 als eigenständige AKI-Prüfdimension, § 37c-Normreferenzen, 3 spezifische AKI-Templates — das hebt das Tool aus dem generischen Einheitsbrei heraus. Die Qualität der Prüfitems im Katalog ist für QB3.2 überraschend gut (Hinweistexte zu Weaningpotenzial, MPBetreibV, NIV). Die generierten Dokumente sind layouttechnisch professionell.

Aber: Für einen AKI-Spezialisten wie IntensivCare24 sind die 3 Template-Inhalte zu dünn (Beatmungsparameter zu grob, kein Weaning-Protokoll, Schulungsnachweis ohne Curriculum), und es fehlen 6 Schlüsseldokumente, ohne die ich in einer MDK-Prüfung nach § 37c nicht bestehen kann. Das Tool deckt den regulatorischen Rahmen ab, nicht den fachlichen Inhalt.

---

*Testdurchführung: Live-API https://qpr.froehlichdienste.de | Verzeichnis /tmp/qpr-p04 | Cookies cj.txt*
