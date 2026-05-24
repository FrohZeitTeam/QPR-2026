# Verständlichkeits-Audit QPR-2026 (Befund #4)

**Datum:** 2026-05-24
**Geprüfter Stand:** aktive Kataloge `qpr_2026_teil_1a_2026_2.yaml`, `qpr_2026_teil_1b_2026_2.yaml`
sowie die Anwender-Schicht `apps/backend/seed/intake/*.yaml` (qb1–qb5).
**Zielgruppe:** Quereinsteiger, migrantisch geführte Dienste, Inhaber:innen ohne Pflegeexamen.
**Methode:** Wiener Sachtextformel (WSTF, 1. Variante) als Proxy je Frage/Hilfetext,
Jargon-Frequenzanalyse über beide Schichten, Code-Review des Glossar-/Tooltip-Mechanismus.

---

## 0. Wichtigster Architektur-Befund (Kontext für alles Folgende)

Es gibt **zwei Textebenen**, die nicht verwechselt werden dürfen:

1. **Checklisten (`seed/checklists/*_2026_2.yaml`)** — die amtlichen Leitfragen in
   **Prüfer-Sprache** (`text` + `help_text` + `evidence_hint`). Diese werden dem Nutzer
   im UI nur **hinter einem „amtlichen Wortlaut anzeigen"-Toggle** (`showOfficial` in
   `IntakeBlock.tsx`) gezeigt — nicht als primärer Lesetext.
2. **Intake (`seed/intake/*.yaml`)** — die **Anwender-Sprache** (`prompt` + `help_text` +
   `options[].label`). Das ist der Text, den der Nutzer im Readiness-Wizard zuerst sieht
   (`IntakeBlock.tsx`, Zeile 281–282).

Befund #4 („Sprache zu fachlich, kein Glossar") trifft **primär auf die Checklisten-Ebene
und auf einzelne Reste in der Intake-Ebene** zu. Die Intake-Schicht ist bereits deutlich
laienfreundlicher umgeschrieben (WSTF-Median 12,1 vs. 15,1 in den Checklisten) **und** es
existiert bereits ein Glossar-/Tooltip-Mechanismus (siehe §3). Befund #4 ist also **teilweise
adressiert**, aber mit relevanten Lücken.

---

## 1. Lesbarkeit — Top 20 schwerste Texte (WSTF)

WSTF-Skala ≈ Schulstufe; höher = schwerer. Werte > 12 gelten als „schwer", > 16 als „sehr schwer".
**Methodenhinweis:** Bei sehr kurzen Stichpunkten (z. B. „Nachweis sozialversicherungspflichtiges
Beschäftigungsverhältnis.") überzeichnet die WSTF, weil der Anteil langer Wörter 100 % erreicht —
diese Werte als *Wortschwere*, nicht als *Satzschwere* lesen. Aussagekräftig sind v. a. die
langen Sätze (hohes SL).

| # | WSTF | SL¹ | Ort | Text (gekürzt) |
|---|------|-----|-----|----------------|
| 1 | 31,9 | 3 | QB5.1.3 help | „Konkrete Behebungsmaßnahmen erkennbar." (Wortschwere) |
| 2 | 27,3 | 4 | QB3.1.3 help | „Wiederkehrender C-Trigger: fehlende Qualifikation." |
| 3 | 25,5 | 3 | QB5.3.2/QB3.3.2 help | „Nachweis sozialversicherungspflichtiges Beschäftigungsverhältnis." |
| 4 | 25,4 | **24** | QB3.3.4 help | „Mögliche Maßnahmenarten: Aufbau/Erhalt Pflegebeziehung, Krisenbewältigung, Handlungsstrategien …" |
| 5 | 25,2 | 5 | QB2.9.3 / QB2.10.3 help | „C: unzureichende Qualifikation; unsystematische Beratung." |
| 6 | 24,8 | 7 | QB2.1.2 help | „Maßnahmen passend zu Beeinträchtigungen/Ressourcen; Wirksamkeitsprüfung erkennbar." |
| 7 | 24,8 | 7 | QB4.2.3 help | „Beratungsanlass; zusätzlich Freitextfeld …" |
| 8 | 24,7 | 8 | QB5.3.4 help | „Größenbeurteilung (Anzahl Personen/Beschäftigte/Einzugsgebiet) …" |
| 9 | 24,6 | **8,7** | QB3.2.6 help | „Bereiche: Gesundheitsüberwachung/Interventionen, Tracheostoma-/Trachealkanülenmanagement …" |
| 10 | 24,3 | 8 | QB5.1.3 text | „Werden geeignete Maßnahmen zur Behebung identifizierter Qualitätsprobleme eingeleitet?" |
| 11 | 24,0 | 4 | QB2.6.3 text | „Werden Hilfsmittel fachgerecht eingesetzt?" |
| 12 | 24,0 | 4 | QB4.2.1 text | „Wurden mögliche Anzeichen wahrgenommen?" (kontextlos: Anzeichen *wovon*?) |
| 13 | 23,9 | 8 | QB2.5.3 help | „C: auffälliger Hautzustand nicht thematisiert/dokumentiert; Hygieneanforderungen missachtet." |
| 14 | 23,8 | 6 | intake (qb4/qb2) prompt | „Beispiel einer eingeleiteten Maßnahme (optional, anonymisiert)" |
| 15 | 23,6 | **14** | intake `qb1_betreuungsangebote_doku` | „Sind die durchgeführten Betreuungsangebote (Beschäftigungen, Aktivierungen, Förderung sozialer Kontakte) …" |
| 16 | 23,3 | 6 | QB2.6.3 help / QB3.2.7 help | „Sachgerechter Einsatz von Hilfsmitteln/künstlicher Ernährung." |
| 17 | 23,2 | 4 | intake prompt | „Besonderheiten der Angehörigenarbeit (optional)" |
| 18 | 22,9 | 7 | QB2.4.2 text | „Wurden verhaltenswirksame Faktoren identifiziert und Maßnahmen eingeleitet?" |
| 19 | 22,4 | 7 | QB3.2.4 text | „Wird die Durchführung innerbetrieblicher Verfahrensweisen regelmäßig überprüft?" |
| 20 | 21,9 | **13** | QB1.3.1 text | „Wurden offenkundige Anzeichen einer Überforderung des Hilfenetzes, abnehmender Versorgungs­bereitschaft …" |

¹ SL = durchschnittliche Satzlänge in Wörtern.

**Kennzahlen (n = 378 Textbausteine):** Median 13,7 · Mittel 14,3 · Max 31,9.
- Checklisten-Leitfragen + Hilfetexte (n = 226): **Median 15,1** → durchgängig „schwer".
- Intake-Prompts (n = 152): **Median 12,1** → an der Grenze „mittel/schwer", klar besser.

**Bewertung:** Die Top-Liste wird von **Checklisten-Hilfetexten** dominiert. Die schlimmsten
*echten* Verständnisprobleme (nicht WSTF-Artefakte) sind die langen Schachtelsätze QB3.3.4,
QB3.2.6, QB1.3.1 und die kontextlosen Fragen QB4.2.1 („Anzeichen" — wovon?) und QB2.6.3.

---

## 2. Fachjargon ohne Klartext-Erklärung — Häufigkeit & Lücken

Frequenz über aktive Kataloge (text/help/evidence/titel) und Intake (prompt/help/options).
Spalte „Glossar?" = ob ein Tooltip-Eintrag in `apps/web/lib/glossary.ts` existiert.

| Begriff | Checkliste | Intake | im Glossar? |
|---|---:|---:|:--:|
| AKI | 7 | 22 | ✅ |
| **Inaugenscheinnahme** | 26 | 2 | ❌ |
| **§ … SGB V/XI** (Paragraphen) | 18 | 9 | ❌ |
| pHKP | 6 | 16 | ✅ |
| KRINKO | 5 | 10 | ✅ |
| Kontinenz/Kontinenzprofil | 5 | 8 | ✅ |
| **Anamnese** | 0 | 13 | ❌ |
| **RKI** | 2 | 8 | ❌ |
| Expertenstandard | 5 | 4 | ✅ |
| Dekubitus | 5 | 2 | ✅ |
| **Trachealkanüle/Tracheostoma** | 4 | 2 | ❌ |
| Behandlungspflege | 0 | 5 | ✅ |
| **edukativ / edukative Maßnahmen** | 2 | 2 | ❌ |
| **Weaning** | 3 | 1 | ❌ |
| **SIS / Strukturmodell** | 1 | 3 | ❌ |
| HKP | 4 | 0 | ✅ |
| Vitalparameter | 2 | 1 | ✅ (als „Vitalwerte") |
| PSA | 2 | 1 | ❌ |
| PEG | 2 | 1 | ✅ |
| **MPBetreibV / Medizinprodukte-Betreiberverordnung** | 1 | 2 | ❌ |
| HKP-RL | 3 | 0 | ✅ (über „HKP") |
| **suprapubisch / transurethral** | 3 | 0 | ❌ |
| **psychoedukativ** | 1 | 1 | ❌ |
| **Stoma** | 2 | 0 | ❌ |
| **Partizipation** | 0 | 2 | ❌ |
| **PDL** | 0 | 2 | ❌ |
| **PDCA** | 0 | 2 | ❌ |
| **NIV** | 2 | 0 | ❌ |
| **Dekanülierung** | 1 | 1 | ❌ |
| **transurethral, PEJ, MRSA, Instillation, Dysphagie, Dehydratation, Timed-up-and-go** | je 1 | 0–1 | ❌ |
| Sturzprophylaxe | 1 | 0 | ✅ |
| DNQP | 0 | 1 | ✅ |

**Positiv-Befund zu den „Schreck-Abkürzungen":** **FEM, CIRS, Braden, MNA, MUST, STRATIFY,
Morse, NRS, BESD, MDK** kommen in **keinem nutzersichtbaren Feld** der aktiven Kataloge oder
Intakes vor — sie stehen nur in **Entwickler-Kommentaren** (z. B. `qb1_1a.yaml`: „KEINE
klinischen Skalen (STRATIFY/Morse, Braden/Norton, MNA/MUST …)"). Die Intake-Schicht vermeidet
klinische Skalen bewusst. **FEM** taucht nur im Kommentar-Rechtsanker (§ 1831 BGB) auf, nicht
in einer Frage. → Der ursprüngliche Befund #4 ist insoweit **überholt**; diese Begriffe sind
kein Nutzerproblem mehr.

**Echte verbleibende Jargon-Probleme (nach Häufigkeit × Laien-Unverständlichkeit):**
1. **Inaugenscheinnahme** (28×) — reines Behördendeutsch, steht in fast jedem `evidence_hint`.
2. **Paragraphen-Verweise** (§ 132a/132l SGB V, § 37/37c SGB V, § 113/71 SGB XI, § 36 SGB XI,
   § 1831 BGB) — 27× ohne Klartext, was die Norm regelt.
3. **Anamnese** (13×, nur Intake) — Quereinsteiger kennen eher „Erstgespräch/Aufnahme".
4. **edukativ / psychoedukativ** (6×) — Fremdwort für „schulend/beratend".
5. **Weaning, Dekanülierung, NIV, Tracheostoma, suprapubisch/transurethral, Dysphagie,
   Instillation, MPBetreibV** — AKI-/HKP-Spezialjargon, geballt in QB3.

---

## 3. Glossar-Abdeckung — Mechanismus existiert, ist aber lückenhaft

**Ja, ein Tooltip-/Glossar-Mechanismus ist implementiert** und produktiv eingebunden:

- **`apps/web/lib/glossary.ts`**
  - `GLOSSARY` (7 Struktur-Begriffe: QPR, QB, Prüfteil 1a/1b, A/B/C/D, MD-Prüfung, Readiness).
  - `FACHBEGRIFFE` (16 Regex-Muster mit Klartext) + `detectFachbegriffe()` — erkennt Begriffe
    automatisch im Fragetext/Hilfetext und rendert je Treffer einen Tooltip-Chip.
- **`apps/web/components/ui/InfoTooltip.tsx`** — barrierearmes ?-Icon (role="tooltip",
  aria-describedby, Fokus-/Hover-Trigger, Kontrast ≥ 7:1).
- **`apps/web/components/readiness/ItemRow.tsx`** (Z. 183–199) ruft `detectFachbegriffe(item.text,
  item.help_text)` auf und zeigt die Chips unter der Frage.
- **`apps/web/components/readiness/IntakeBlock.tsx`** (Z. 281–282) hängt den Intake-`help_text`
  als InfoTooltip an den Prompt.

**Bereits abgedeckt (FACHBEGRIFFE):** Dekubitus, Kontraktur, PEG, HKP, AKI, pHKP, KRINKO, FEM,
CIRS, DNQP, Expertenstandard, Sturzprophylaxe, Behandlungspflege, Kontinenz/Inkontinenz,
Vitalwerte/-parameter, Verordnungstreue.

**Glossar-Lückenliste (kommt vor, aber kein Tooltip-Eintrag):**

| Lücke | Vorkommen | Vorschlag Tooltip-Text |
|---|---:|---|
| **Inaugenscheinnahme** | 28× | „In-Augenschein-Nahme: der Prüfer sieht sich die Sache vor Ort selbst an (z. B. Wohnung, Hilfsmittel, Hautzustand)." |
| **§-Verweise SGB V/XI** | 27× | je Paragraph 1 Halbsatz, z. B. „§ 37c SGB V = Recht auf außerklinische Intensivpflege zu Hause". |
| **Anamnese** | 13× | „Erstgespräch bei Aufnahme: Erfassen von Vorgeschichte, Gewohnheiten, Einschränkungen." |
| **edukativ / psychoedukativ** | 6× | „edukativ = anleitend/schulend; psychoedukativ = Aufklärung über die psychische Erkrankung." |
| **Weaning** | 4× | „Beatmungsentwöhnung: schrittweises Abtrainieren vom Beatmungsgerät." |
| **Tracheostoma / Trachealkanüle** | 6× | „künstlicher Luftröhrenzugang am Hals (Stoma) mit eingelegtem Röhrchen (Kanüle)." |
| **Dekanülierung** | 2× | „Entfernen der Trachealkanüle, wenn sie nicht mehr nötig ist." |
| **NIV** | 2× | „nicht-invasive Beatmung über eine Maske (statt über einen Schlauch in der Luftröhre)." |
| **Stoma** | 2× | „künstlich angelegter Körperausgang (z. B. künstlicher Darmausgang)." |
| **suprapubisch / transurethral** | 3× | „Blasenkatheter durch die Bauchdecke (suprapubisch) bzw. durch die Harnröhre (transurethral)." |
| **Dysphagie** | 1× | „Schluckstörung." |
| **Dehydratation** | 1× | „Flüssigkeitsmangel/Austrocknung." |
| **MPBetreibV** | 3× | „Medizinprodukte-Betreiberverordnung: Regeln für Betrieb/Wartung von Geräten." |
| **PSA** | 3× | „Persönliche Schutzausrüstung: Handschuhe, Schürze, Maske." |
| **RKI** | 10× | „Robert Koch-Institut: Bundesbehörde, gibt die Hygiene-Empfehlungen (KRINKO) heraus." |
| **SIS / Strukturmodell** | 4× | „Strukturierte Informationssammlung: vereinfachte, entbürokratisierte Pflegedoku." |
| **PDL** | 2× | „Pflegedienstleitung: verantwortliche Pflegefachperson." |
| **PDCA** | 2× | „Plan-Do-Check-Act: Verbesserungskreis – planen, tun, prüfen, anpassen." |
| **MRSA / Instillation / PEJ / Timed-up-and-go** | je 1× | Kurzdefinition ergänzen. |

**Strukturelle Glossar-Schwäche:** `detectFachbegriffe()` läuft im UI nur über **Fragetext +
Hilfetext**, **nicht** über `evidence_hint`. Genau dort sitzt aber „Inaugenscheinnahme" (28×).
Solange der Evidence-Hint nicht einbezogen wird, bleibt der häufigste Fachbegriff unerklärt.

---

## 4. Leichte-Sprache-Eignung & 5 Vorher/Nachher-Umformulierungen

**Generelle Diagnose:** Die **Checklisten** sind durchgängig in **Prüfer-Sicht** formuliert
(„Wurden … erfasst?", „Liegt … vor?", Nominalstil, Passiv). Die **Intake-Schicht** ist bereits
in **Anwender-Sicht** umgestellt („Wie sammeln Sie …?", „Wie reagieren Sie, wenn …?") und nutzt
konkrete Alltagsbeispiele. Das ist genau das richtige Muster; die folgenden Beispiele zeigen es
für die noch nicht (gut) umgesetzten Fälle.

**1. QB4.2.1 (Checkliste) — kontextlos & passiv**
- Vorher: „Wurden mögliche Anzeichen wahrgenommen?"
- Nachher: „Ist Ihnen bei einer versorgten Person etwas aufgefallen, das auf Gewalt,
  Vernachlässigung oder Unterversorgung hindeuten könnte?"

**2. QB3.3.4 (Checkliste, 24-Wort-Aufzählung) — Schachtelsatz**
- Vorher: „Sind die Maßnahmen bedarfsgerecht und stärken sie Alltagsbewältigung und
  Pflegeakzeptanz? … Aufbau/Erhalt Pflegebeziehung, Krisenbewältigung, Handlungsstrategien
  zur Krisenvermeidung, Förderung Alltags-/Kommunikationskompetenz …"
- Nachher: „Helfen Ihre Maßnahmen der Person, ihren Alltag zu bewältigen? Zum Beispiel: eine
  Vertrauensbeziehung aufbauen, in Krisen helfen, eine feste Tagesstruktur geben, im Umgang
  mit der Erkrankung beraten (psychoedukativ)." (kurze Sätze + Beispiel-Liste)

**3. QB2.6.3 (Checkliste) — „Hilfsmittel" zu abstrakt**
- Vorher: „Werden Hilfsmittel fachgerecht eingesetzt?"
- Nachher: „Setzen Sie Ess- und Trinkhilfen sowie eine künstliche Ernährung (z. B. PEG-Sonde)
  fachgerecht ein und halten Sie das fest?"

**4. „Inaugenscheinnahme" (28× in evidence_hint)**
- Vorher: „Inaugenscheinnahme; Befragung; Pflegedokumentation"
- Nachher: „Der Prüfer sieht sich die Situation vor Ort selbst an, fragt nach und prüft die
  Pflegedokumentation."

**5. QB1.3.1 (Checkliste, 13-Wort-Satz mit drei Fachbegriffen)**
- Vorher: „Wurden offenkundige Anzeichen einer Destabilisierung erkannt (z. B. Überforderung
  des Hilfenetzes, abnehmende Pflegebereitschaft oder Selbstpflegefähigkeit)?"
- Nachher: „Merken Sie es, wenn die Versorgung zu kippen droht? Zum Beispiel: Angehörige sind
  überfordert, helfen weniger, oder die Person kann sich selbst immer schlechter versorgen."

---

## 5. Empfehlungen (priorisiert)

1. **Evidence-Hint in die Glossar-Erkennung aufnehmen.** `detectFachbegriffe()` zusätzlich über
   `item.evidence_hint` laufen lassen — sonst bleibt „Inaugenscheinnahme" (häufigster Begriff)
   dauerhaft unerklärt. Ein-Zeilen-Änderung in `ItemRow.tsx`/`IntakeBlock.tsx`.
2. **Glossar-Lücken schließen** (§3-Tabelle): mindestens die Top-Lücken Inaugenscheinnahme,
   Anamnese, RKI, edukativ, Weaning/Tracheostoma/NIV/Dekanülierung, SIS/Strukturmodell, PSA,
   PDCA, PDL, MPBetreibV in `FACHBEGRIFFE` ergänzen.
3. **§-Paragraphen mit Klartext-Tooltip versehen.** Eigenes Regex-Muster `§\s*\d+\w*\s*SGB\s*[VX]+`
   → generischer Tooltip „Gesetzes-Grundlage" plus Mini-Mapping der vorkommenden Paragraphen.
4. **Die schwersten Checklisten-Hilfetexte entschachteln** (QB3.3.4, QB3.2.6, QB1.3.1, QB5.x):
   lange Aufzählungssätze in Stichpunkt-Listen mit kurzen Sätzen überführen.
5. **Kontextlose Kurzfragen erden** (QB4.2.1, QB2.6.3): Bezugsobjekt + Alltagsbeispiel ergänzen
   — das Intake-Muster („Wie reagieren Sie, wenn …?") konsequent auch dort anwenden.
6. **Anamnese / edukativ in der Intake-Schicht ersetzen** durch „Erstgespräch/Aufnahme" bzw.
   „schulend/beratend" — oder zumindest Tooltip dranhängen (Anamnese kommt 13× nur im Intake vor).
7. **Befund #4 im QM-Register aktualisieren:** Die Behauptung „kein Glossar" stimmt nicht mehr
   (Mechanismus existiert); FEM/CIRS/Braden/MNA sind nicht mehr nutzersichtbar. Befund von
   „fehlend" auf „teilweise gelöst, Lücken im Glossar-Scope und bei §-/Latein-Begriffen" herabstufen.
