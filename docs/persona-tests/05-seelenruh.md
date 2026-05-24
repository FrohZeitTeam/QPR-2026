# Persona-Test 05 — Sandra Vogt, Seelenruh ambulant
**Testdatum:** 24.05.2026  
**Persona:** Sandra Vogt, 39, FKP Psychiatrie, Leiterin „Seelenruh ambulant"  
**Prüfteil:** 1a (Teil 1a — Ambulanter Pflegedienst)  
**Test-Account:** p05.seelenruh@qpr-test.de | org_id=24 | user_id=25  
**Assessment-ID:** 13 | Public Token: 1a5c8abf5f4543ec9e8ea17b9cfb43cd

---

## Persona & Problem

Sandra Vogt leitet einen psychiatrischen ambulanten Pflegedienst mit Schwerpunkt psychiatrische häusliche Krankenpflege (pHKP) nach HKP-RL Ziffer 27a. Ihr Kernproblem: Standard-QM-Tools und Prüfvorbereitungstools ignorieren die fachlichen Spezifika der pHKP vollständig. In der Prüfvorbereitung fehlen regelmäßig:

- **Krisenplan-Dokumentation**: Frühwarnzeichen, personenspezifische Deeskalationsstrategien, Notfallkontaktkette
- **Interprofessionelle Fallbesprechungsprotokolle**: Koordination mit Psychiater, SpDi (Sozialpsychiatrischer Dienst), Tagesstätte, gesetzliche Betreuung
- **Psychoedukations-Nachweise**: Strukturierter Einbezug von Angehörigen nach § 132a SGB V
- **Aufnahmedokumentation pHKP-spezifisch**: ärztlicher Behandlungsplan, Frühwarnzeichen bereits bei Aufnahme

Standard-QM-Software bildet diese Anforderungen entweder gar nicht oder unter allgemeinen „Kommunikation mit Ärzten"-Feldern ab. Sandra hofft, dass QPR-2026 pHKP als eigenständige Versorgungsform mit passenden Dokumenten versteht.

---

## Onboarding

**Ergebnis: Reibungslos. 2/2 Punkte.**

```json
POST /api/org/onboard
→ user.id=25, org_id=24, role="inhaber", is_active=true
```

- Registrierung sofort erfolgreich, keine Email-Verifikationsschranke (gut für Testzwecke, DSGVO-Hinweis: für Prod ggf. Double-Opt-In erwägen)
- `pruefteil: "1a"` korrekt zugeordnet
- Keine Abfrage von IK-Nummer, Anschrift oder pHKP-spezifischer Qualifikation bei Onboarding → Org-Profil bleibt unvollständig (IK: „—" im gesamten Mappe-PDF sichtbar)
- **Fachkritik**: Für einen spezialisierten pHKP-Dienst wäre ein Hinweis sinnvoll, dass QB3.3 nur dann vollständig geprüft wird, wenn pHKP im Leistungsspektrum angehakt ist

---

## Readiness-Check

**Ergebnis: QB3.3 pHKP ist korrekt im Katalog abgebildet. Qualität: gut, aber mit Lücken in den Hinweistexten.**

### Kataloggüte QB3.3

| Item | Titel | Help-Text-Qualität |
|------|-------|-------------------|
| QB3.3.1 | Sachgerechte Aufnahme | Gut — HKP-RL Ziffer 27a, Behandlungsplan explizit |
| QB3.3.2 | Reaktion auf Krisensituationen | **Schwach** — nur „D: keine Krisenbewältigung", keine positiven Kriterien |
| QB3.3.3 | Verordnungsgemäße Erbringung | OK |
| QB3.3.4 | Alltagsbewältigung/Pflegeakzeptanz | **Gut** — Maßnahmenarten vollständig aufgeführt (Psychoedukation, Tagesstruktur, etc.) |
| QB3.3.5 | Anleitung Angehörige | Akzeptabel, aber kein Hinweis auf Frequenz/Nachweis |
| QB3.3.6 | Kommunikation Arzt+weitere | Gut — SpDi, Fallbesprechungen explizit |
| QB3.3.7 | Vertragstreue § 132a | OK |

**Fachkritik QB3.3.2**: Der Help-Text nennt nur die D-Bewertung. Für die Prüfvorbereitung fehlt die Positivdefinition: Was macht einen „guten" Krisenplan aus? Frühwarnzeichen dokumentiert? Plan mit versorgter Person abgestimmt? Notfallkontaktkette hinterlegt? Das bleibt unklar und lässt Pflegedienstleitungen im Ungewissen.

**Fachkritik QB3.3.4**: Die aufgeführten Maßnahmenarten (Aufbau Pflegebeziehung, Handlungsstrategien Krisenvermeidung, orientierungsfördernde Maßnahmen) sind fachlich korrekt und entsprechen dem Güterahmen der pHKP. Positiv überraschend.

**Bewertungslogik**: Assessment korrekt verarbeitet.
- 78/84 Items beantwortet (93%), QB4 Freitext nicht beantwortet
- QB3 gesamt: 13× A, 4× B, 2× C (Worst: C → Ampel rot)
- Identifizierte Lücken QB3: QB3.3.2 (Krisenbewältigung) und QB3.3.5 (Angehörigenanleitung) — fachlich korrekt als Schwachstellen eingestuft

---

## pHKP-Dokumente (Fachkritik)

### Template-Übersicht

| Template-ID | Titel | QB-Bezug |
|-------------|-------|----------|
| `phkp_aufnahmedokumentation` | pHKP-Aufnahmedokumentation | QB3.3.1 |
| `phkp_krisenplan` | pHKP-Krisenplan | QB3.3.2 |
| `fallbesprechungsprotokoll_phkp` | Fallbesprechungsprotokoll (pHKP) | QB3.3.6 |

Alle drei Templates werden generiert (doc_id: 38, 40, 41), sind PDF, je 3 Seiten.

---

### pHKP-Aufnahmedokumentation (doc_id=38, `phkp_aufnahmedokumentation`)

**Struktur**: Dokumentenlenkungsblock + Zweck + Felder + Mitgeltende Unterlagen + Änderungshistorie.

**Was vorhanden ist:**
- Feld „Verordnete Maßnahmen / Ziele (Arzt)" — korrekt
- Feld „Behandelnde:r (Fach-)Ärzt:in / SpDi" — gut, SpDi explizit
- Feld „Ressourcen / Tagesstruktur" — fachlich wertvoll
- **Feld „Krisenfrühwarnzeichen"** — vorhanden, das ist das Kernfeld für pHKP
- Feld „Vereinbarungen zur Mitwirkung"

**Fachkritik — Was fehlt:**
1. **Diagnosegruppen-Zuordnung fehlt**: Für pHKP ist die ICD-10-Diagnose (z. B. F20.x, F31.x, F32.x) relevant, da der MD prüft ob die Verordnung indikationsgerecht ist. Kein Diagnosefeld.
2. **Einwilligungsmanagement fehlt**: Bei psychiatrischen Patienten ist dokumentierte Einwilligung in Behandlung/Datenweitergabe sensibel (BGB § 630d, ggf. Betreuungsrecht). Kein entsprechendes Feld.
3. **Suizidalitäts-Ersteinschätzung fehlt**: In der pHKP-Aufnahme ist eine strukturierte Ersteinschätzung der Suizidalität (z. B. nach Columbia-Protokoll oder eigener Einschätzung) Pflegestandard. Das Feld „Krisenfrühwarnzeichen" ist zu generisch.
4. **Schnittstelle gesetzliche Betreuung fehlt**: Ob eine gesetzliche Betreuung besteht und wer Betreuer ist, wird nicht erfragt — obwohl dies direkte Auswirkung auf Handlungskompetenz und Dokumentationspflicht hat.
5. **Blank-Formular-Variante**: Keine `fillable:true`-Variante (kein ausfüllbares PDF/DOCX). Die AKI- und Risikoassessment-Templates haben das, pHKP nicht.

**Gesamturteil**: Brauchbarer Startpunkt, aber ein echtes Psychiatrie-Team wird das Dokument erheblich erweitern müssen. Nicht praxisreif in Rohform.

---

### pHKP-Krisenplan (doc_id=40, `phkp_krisenplan`)

**Struktur**: Dokumentenlenkung + Krisenplan-Felder + Mitgeltende Unterlagen.

**Was vorhanden ist:**
- „Individuelle Frühwarnzeichen" — Kernfeld, vorhanden ✓
- „Hilfreiche Strategien / Deeskalation" — vorhanden ✓
- „Was vermieden werden sollte" — vorhanden ✓ (fachlich wichtig: kontraproduktive Reize)
- „Vereinbarte Schritte bei Eskalation" — vorhanden ✓
- „Notfallkontakte (Arzt, Krisendienst, Klinik, Bezugsperson)" — vorhanden ✓
- **„Vorgehen bei Selbst-/Fremdgefährdung"** mit Verweis auf 112 / 116117 / Krisendienst — vorhanden ✓
- Hinweis „Plan mit der versorgten Person abstimmen" — datenschutzrechtlich und ethisch wichtig, vorhanden ✓

**Fachkritik — Was fehlt:**
1. **Dreistufige Krisenleiter fehlt**: Praxiserprobte Krisenplanung unterscheidet Frühwarnzeichen → Krisensymptome → akute Gefährdung mit jeweils anderen Handlungsschritten. Das Dokument hat nur eine undifferenzierte Eskalationsstufe.
2. **Unterschrift der versorgten Person fehlt**: Für einen wirksamen Krisenplan ist die Mitarbeit und Zustimmung des Patienten fachlich und rechtlich essenziell. Kein Unterschriftsfeld.
3. **Bezugstherapeut / psychiatrische Ambulanz**: Unterschied zwischen behandelndem Psychiater (Verordner) und therapeutischer Bezugsperson (z. B. Therapeutin in psychiatrischer Institutsambulanz) wird nicht differenziert.
4. **Wirksamkeitsüberprüfung / Revision**: Krisenplan muss regelmäßig aktualisiert werden (mindestens bei klinischer Zustandsänderung). Revisionsfeld fehlt (nur generisches „Nächste Revision"-Feld im Dokumentenlenkungsblock).
5. **Keine Barrierefreiheit**: Psychiatrische Patienten mit Leseschwäche oder kognitiver Einschränkung profitieren von einfacher Sprache, Symbolen oder Farbanker. Das PDF ist rein textbasiert.

**Datenschutz**: Das Dokument enthält keine Personenidentifikatoren — nur ein Kürzelfeld. Das ist korrekt (personenbezogene Daten im separaten System), aber der Hinweis auf getrennte Datenhaltung fehlt im Dokument selbst.

**Gesamturteil**: Struktur ist fachlich solide und besser als erwartet — die sieben Felder decken die Grundanforderungen ab. Für eine professionelle pHKP-Einrichtung fehlt die dreistufige Krisenleiter und die Unterschriftszeile. **Nutzbar als Grundlage, muss fachlich ergänzt werden.**

---

### Fallbesprechungsprotokoll pHKP (doc_id=41, `fallbesprechungsprotokoll_phkp`)

**Struktur**: Dokumentenlenkung + Fallbesprechungs-Felder + Mitgeltende Unterlagen.

**Was vorhanden ist:**
- „Teilnehmende (Funktion)" — wichtig für interprofessionellen Nachweis ✓
- „Besprochene Themen / Befunde" — vorhanden ✓
- „Vereinbarungen / Maßnahmen" + „Verantwortlich / Frist" — vorhanden ✓
- „Nächste Besprechung" — vorhanden ✓
- Norm-Verweis auf HKP-RL Ziffer 27a + § 37 SGB V ✓
- Mitgeltende Unterlagen: SpDi, Arzt explizit erwähnt ✓

**Fachkritik — Was fehlt:**
1. **Anlass der Fallbesprechung fehlt**: Geplant/Routinebesprechung vs. Akutbesprechung wegen Krise/Dekompensation? Das ist ein wesentlicher Unterschied für die QB-Bewertung.
2. **Schweigepflichtentbindung**: Bei einer interprofessionellen Besprechung (z. B. mit SpDi, Tagesstätte) muss dokumentiert sein, dass die versorgte Person der Informationsweitergabe zugestimmt hat. Kein Feld vorhanden.
3. **Einrichtungen/Institutionen fehlen**: Nur „Teilnehmende (Funktion)" — kein Feld für Institution/Träger. Bei Multi-Institutionen-Besprechungen (SpDi + Psychiater + Pflegedienst + Betreuungsstelle) ist das relevant.
4. **Kein strukturiertes Assessment-Ergebnis**: Bei Fallbesprechungen in der pHKP sollte der aktuelle psychische Status (z. B. GAF-Score, einfache Einschätzung) dokumentiert werden. Das fehlt vollständig.

**Gesamturteil**: Das Protokoll ist ein funktionsfähiges Basisformular, aber ohne Schweigepflichtentbindungs-Feld datenschutzrechtlich unvollständig für reale interprofessionelle Besprechungen.

---

### Fehlende pHKP-Templates (nicht vorhanden, aber fachlich notwendig)

| Fehlender Template | QB-Bezug | Begründung |
|--------------------|----------|------------|
| **pHKP-Maßnahmenplan / Psychoedukations-Nachweis** | QB3.3.4 | Dokumentation der Alltagsbewältigungs-/Psychoedukationsmaßnahmen |
| **Angehörigen-Beratungsnachweis pHKP** | QB3.3.5 | Nachweis strukturierter Angehörigeneinbindung (besonders wichtig bei C-Bewertung) |
| **Qualifikationsmatrix pHKP** | QB3.3.7 | Nachweis besonderer Qualifikation nach § 132a Abs. 4 SGB V für pHKP-Personal |
| **Behandlungsplan-Übernahmeprotokoll** | QB3.3.3 | Nachweis dass ärztlicher Behandlungsplan erhalten und in Pflegeplanung überführt wurde |

---

## Mappe & PDF-Qualität

**Mappe:** 11 Seiten, PDF 1.7, 93 KB — korrekte Zusammenstellung.

**Positiv:**
- Seite 2 (Checkliste offene Punkte) ist gut strukturiert: QB1-QB5 mit konkreten Nachweisen, darunter explizit die drei pHKP-Entwürfe als „zu prüfen & freizugeben"
- Branding korrekt: „Seelenruh ambulant" auf allen Seiten
- ENTWURF-Wasserzeichen und Haftungshinweis auf jeder Seite — rechtlich korrekt
- Normreferenzen (HKP-RL Ziffer 27a, § 37 SGB V) auf allen pHKP-Dokumenten vorhanden

**Negativ:**
- IK-Nummer durchgehend „—" da Org-Profil nicht ausgefüllt → beim MD-Termin nicht vorzeigbar
- Kein Inhaltsverzeichnis in der Mappe
- Alle pHKP-Dokumente sind nur 3 Seiten lang — für echte Nutzung zu knapp bemessen (kein Raum für mehrere Falleinträge)
- Keine ausfüllbaren PDF-Formularfelder (keine `fillable:true`-Variante bei pHKP-Templates)
- Report-PDF ist ebenfalls nicht lesbar per `strings` (korrekt verschlüsseltes/komprimiertes PDF), pypdf extrahiert jedoch Inhalte korrekt

**Report (report.pdf, 7 Seiten):**
- Readiness-Score 93% (78/84 Items)
- QB3-Lückenliste korrekt: QB3.3.2 und QB3.3.5 als Handlungsbedarf identifiziert
- Ampellogik: QB3 rot (worst=C) — nachvollziehbar und korrekt
- Lückenliste gut strukturiert mit Evidence-Hints

---

## Zufriedenheit & Zahlungsbereitschaft

**Gesamteindruck:** Positiv überrascht, mit deutlichen Vorbehalten.

**Was Sandra zufriedenstellt:**
- pHKP wird als eigenständiger QB3.3-Block erkannt — das ist in keinem anderen Tool so
- Die drei Kerntemplates (Aufnahme, Krisenplan, Fallbesprechung) existieren und sind namentlich korrekt benannt
- Der Krisenplan hat die richtigen Felder (Frühwarnzeichen, Deeskalation, Notfallkontakte)
- Fallbesprechungsprotokoll nennt SpDi und ärztliche Kommunikation explizit
- Lückenbericht zeigt korrekt QB3.3.2 und QB3.3.5 als Schwachstellen
- Preis: 80 €/Monat

**Was Sandra nicht zufriedenstellt:**
- Krisenplan ohne dreistufige Krisenleiter — in der Psychiatrie ist das der Qualitätsstandard
- Kein ausfüllbares PDF (fillable) für pHKP-Dokumente — alle anderen Dienste bekommen Klemmbrett-Formulare für ihre Pflege
- Schweigepflichtentbindungs-Feld im Fallbesprechungsprotokoll fehlt — datenschutzrechtlich nicht einsetzbar ohne manuelle Ergänzung
- Suizidalitätseinschätzung in der Aufnahmedokumentation fehlt
- Keine Vorlage für Psychoedukations- und Angehörigenberatungs-Nachweis

**Zahlungsbereitschaft:** **„Ja, aber zögerlich."** QPR-2026 ist das einzige Tool, das pHKP überhaupt kennt. Für die allgemeine Prüfvorbereitung (QB1, QB2, QB5) ist es solide. Für die pHKP-spezifische Tiefe ist es noch nicht vollständig. Sandra würde es nutzen, aber sie müsste die Krisenplan- und Fallbesprechungsvorlage intern erheblich überarbeiten.

80 €/Monat: Bei aktuellem Stand **knapp gerechtfertigt** — wenn die fillable-Varianten für pHKP nachgeliefert werden und der Krisenplan um die dreistufige Krisenleiter + Unterschriftsfeld erweitert wird, wäre die Entscheidung eindeutig Ja.

---

## Top-3-Wünsche

1. **Dreistufiger Krisenplan mit Unterschriftsfeld** (`phkp_krisenplan`): Frühwarnzeichen → Krisensymptome → akute Gefährdung als separate Stufen, plus Unterschriftsfeld der versorgten Person und des Bezugspflegenden. Das ist psychiatrischer Qualitätsstandard (Copeland WRAP, S3-Leitlinie Schizophrenie).

2. **Schweigepflichtentbindungs-Feld im Fallbesprechungsprotokoll** (`fallbesprechungsprotokoll_phkp`): Ein Pflichtfeld mit Checkbox „Einwilligung zur Informationsweitergabe liegt vor (Datum: ___)" macht das Dokument überhaupt erst rechtssicher für interprofessionelle Besprechungen mit externen Akteuren (SpDi, Tagesstätte).

3. **Template „pHKP-Angehörigenberatungs-Nachweis"** (neues Template, QB3.3.5): Das ist die häufigste C-Bewertung in pHKP-Einrichtungen. Ein einfaches Protokollformular (Datum, Thema, Teilnehmende, Unterschrift) würde diesen systemischen Schwachpunkt direkt beheben.

---

## Gesamturteil

**3,5 / 5**

QPR-2026 leistet das fachlich Grundlegende: QB3.3 existiert als eigenständiger Block, die drei pHKP-Templates sind erkennbar psychiatriebezogen und besser als erwartet. Die Krisenplan-Struktur geht in die richtige Richtung. Für eine professionelle pHKP-Einrichtung ist das Angebot jedoch noch nicht fertig: fehlende Schweigepflichtentbindung, keine fillable PDFs, kein dreistufiger Krisenplan und fehlende Templates für QB3.3.4/QB3.3.5 sind handwerkliche Lücken, die in der echten Anwendung sofort auffallen.
