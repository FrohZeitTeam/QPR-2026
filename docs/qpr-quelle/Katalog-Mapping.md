# QPR-Katalog — Mapping- und Gap-Bericht (alt → neu)

> **Zweck.** Dokumentiert die Unterschiede zwischen dem bestehenden Seed-Katalog
> (`apps/backend/seed/checklists/qpr_2026_teil_1a.yaml` / `_1b.yaml`, Version
> `2026.1`) und dem neu gefassten Entwurf
> (`docs/qpr-quelle/proposed/qpr_2026_teil_1a.DRAFT.yaml` / `_1b.DRAFT.yaml`,
> Version `2026.2`), der getreu an die echte QPR-Struktur (Wissensbasis
> `QPR-1a-Wissensbasis.md` / `QPR-1b-Wissensbasis.md`) angepasst ist.
>
> **Kernbefund.** Der alte Seed-Katalog war eine *plausible Eigenkonstruktion*,
> deckt sich aber strukturell **nicht** mit den amtlichen QPR-Bögen. Insbesondere
> 1b war komplett falsch strukturiert (1a-Klon mit QB1/QB2/QB4/QB5 statt der
> schlanken 3-Bereiche-Struktur QB1/QB2/QB3).

---

## 1. Strukturvergleich Teil 1a

### 1.1 Qualitätsbereiche

| QB | ALT (2026.1) — Titel | NEU (2026.2) — Titel (amtlich) | Aspekte alt → neu | Bewertung |
|----|----------------------|-------------------------------|-------------------|-----------|
| QB1 | Allgemeine und risikobezogene Aspekte | Unabhängig von vereinbarten Leistungen zu prüfende Aspekte | 4 → 3 (1.1–1.3) | A–D |
| QB2 | Individuell vereinbarte Leistungen | Versorgung im Rahmen der individuell vereinbarten Leistungen | 6 → 10 (2.1–2.10) | A–D |
| QB3 | Ärztlich verordnete Maßnahmen | Maßnahmen im Rahmen ärztlich verordneter Leistungen | 7 → 3 (3.1 generisch + 3.2 AKI + 3.3 pHKP) | A–D je Maßnahme |
| QB4 | Weitere personenbezogene Aspekte | Sonstige Qualitätsaspekte in der personenbezogenen Prüfung | 4 → 2 (4.1–4.2) | **kein Score** (Freitext) |
| QB5 | Organisatorische/einrichtungsbezogene Aspekte | Einrichtungsbezogene Qualitätsaspekte: QM und Hygiene | 6 → 3 (5.1–5.3) | **binär ja/nein** |

### 1.2 Aspekt-Mapping 1a (alt → neu)

| ALT aspect_code (Titel) | NEU aspect_code (amtlicher Titel) | Status |
|-------------------------|-----------------------------------|--------|
| QB1.1 Aufnahme-/Informationsmanagement | QB1.1 Aufnahmemanagement | umbenannt/präzisiert |
| QB1.2 Risikoerfassung | QB1.2 Erfassung von/Reaktion auf Risiken und Gefahren | umbenannt; Inhalt verschoben |
| QB1.3 Reaktion auf Risiken/Destabilisierung | QB1.3 …Anzeichen einer Destabilisierung… | umbenannt |
| QB1.4 Erstgespräch und Versorgungsplanung | — | **entfällt** (war eigene Erfindung; geht in QB1.1 auf) |
| — | (QB1 hat amtlich nur 1.1–1.3) | — |
| QB2.1 Mobilität | QB2.1 Unterstützung im Bereich der Mobilität | beibehalten/präzisiert |
| QB2.2 Körperpflege | QB2.5 Unterstützung bei der Körperpflege | verschoben/umnummeriert |
| QB2.3 Ernährung/Flüssigkeit | QB2.6 Nahrungs-/Flüssigkeitsaufnahme | verschoben |
| QB2.4 Ausscheidung/Kontinenz | QB2.7 Ausscheidung | verschoben |
| QB2.5 Kommunikation/Psychosoziales/Aktivierung | QB2.3 Kommunikation (+ Teile in 2.4/2.8) | aufgeteilt |
| QB2.6 Häusliche Umgebung/Sicherheit | — | **entfällt** als eigener QB2-Aspekt (gehört amtlich zu QB1.2 Risiken/Gefahren) |
| — | QB2.2 Beeinträchtigte Kognition | **neu** (amtlich) |
| — | QB2.4 Verhaltensauffälligkeiten/psychische Problemlagen | **neu** (amtlich) |
| — | QB2.8 Gestaltung Alltagsleben/soziale Kontakte | **neu** (amtlich) |
| — | QB2.9 Anleitung/Beratung pflegender An-/Zugehöriger | **neu** (amtlich) |
| — | QB2.10 Anleitung/Beratung der versorgten Person (Selbstpflege) | **neu** (amtlich) |
| QB3.1–QB3.7 (Medikamente, Wunde, Schmerz, Injektion, Katheter, Vitalwerte, Doku) | QB3.1 (generisches Schema für die 31 HKP-Maßnahmen 3.1.1–3.1.31) | **grundlegend umgebaut** — alte themenbezogene Aspekte sind keine amtliche QPR-Struktur |
| — | QB3.2 Außerklinische Intensivpflege (AKI) | **neu** (amtliche Sonderform, § 37c SGB V) |
| — | QB3.3 Psychiatrische häusliche Krankenpflege (pHKP) | **neu** (amtliche Sonderform, Ziffer 27a) |
| QB4.1 Zusammenarbeit Angehörige | QB4.1 Zusammenarbeit mit An-/Zugehörigen | beibehalten; **Score entfällt** |
| QB4.2 Gewalt/Vernachlässigung/Unterversorgung | QB4.2 …Gewalt, Vernachlässigung, Unterversorgung | beibehalten; **Score entfällt** |
| QB4.3 Freiheitsentziehende Maßnahmen | — | **entfällt aus QB4** (im amtlichen QB4 nicht enthalten; FeM sind Anlass-/Anlassprüfungsthema) |
| QB4.4 Autonomie/Schutz vor Übergriffen | — | **entfällt aus QB4** (nicht Teil des amtlichen QB4) |
| QB5.1 QM-System/QM-Handbuch | QB5.1 Internes QM und Behebung von Qualitätsdefiziten | konsolidiert |
| QB5.2 Personalqualifikation/Fortbildung | QB5.3 (Teilaspekt Qualifikation) | konsolidiert in 5.3 |
| QB5.3 Verantwortliche Pflegefachperson | QB5.3 Qualifikation/Aufgabenwahrnehmung verantw. Pflegefachperson | beibehalten/erweitert |
| QB5.4 Hygieneplan/Infektionsschutz | QB5.2 Hygiene | umnummeriert |
| QB5.5 Dienst-/Tourenplanung | QB5.3 (Prüffrage 6 Dienstplanung) | konsolidiert in 5.3 |
| QB5.6 Beschwerde-/Risikomanagement/Datenschutz | — | **entfällt** als eigener Aspekt (amtlich keine eigene QB5-Position; QM-Teile in 5.1) |

**Hinweis QB3 (zentral):** Amtlich wird QB3 **pro versorgter Person je
verordneter Maßnahme** mit A/B/C/D bewertet. Die 31 Einzelmaßnahmen (3.1.1–3.1.31)
teilen sich ein **gemeinsames Prüfschema** (3 generische Leitfragen + 1 optionale
maßnahmenspezifische LF4 „Stand des Wissens"). Im Entwurf sind diese 4 Leitfragen
als `QB3.1.1`–`QB3.1.4` abgebildet; die 31 Maßnahmen sind im `help_text` von
`QB3.1.1` aufgelistet. Eine echte „je-Maßnahme"-Instanziierung kann das Datenmodell
derzeit nicht abbilden (siehe Abschnitt 4).

---

## 2. Strukturvergleich Teil 1b (vollständiger Umbau)

Die alte 1b-Struktur war ein **1a-Klon** (QB1/QB2/QB4/QB5 mit risikobezogenen,
behandlungspflegenahen und einrichtungsbezogenen Aspekten). Das ist **falsch**:
1b (Betreuungsdienste) hat amtlich nur **drei** Qualitätsbereiche und ist deutlich
schlanker (kein Trigger-Mechanismus, alle Aspekte werden geprüft).

| QB | ALT (2026.1) | NEU (2026.2) — amtlich | Bewertung |
|----|--------------|------------------------|-----------|
| QB1 | Allgemeine/risikobezogene Aspekte (4 Aspekte) | Unabhängig und abhängig von vereinbarten Leistungen (1.1–1.4) | A–D |
| QB2 | Individuell vereinbarte Betreuungsleistungen (5 Aspekte) | Sonstige Qualitätsaspekte (2.1–2.2) | **kein Score** (Freitext) |
| QB3 | *(im Alt-Katalog gar nicht vorhanden)* | Einrichtungsbezogene Aspekte: QM und Hygiene (3.1–3.3) | **binär ja/nein** |
| QB4 | Weitere personenbezogene Aspekte (4 Aspekte) | **entfällt** (kein QB4 in 1b) | — |
| QB5 | Organisatorische/einrichtungsbezogene Aspekte (6 Aspekte) | **entfällt** als QB5; Inhalt geht teilweise in das neue **QB3** (QM/Hygiene/Fachkraft) | — |

### 2.1 Aspekt-Mapping 1b (alt → neu)

| ALT | NEU | Status |
|-----|-----|--------|
| QB1.1 Aufnahme-/Informationsmanagement | QB1.1 Aufnahmemanagement | umbenannt (jetzt nur 2 Leitfragen, kein Schweigepflicht-Item) |
| QB1.2 Risikoerfassung im Betreuungskontext | QB1.2 Erfassung von/Reaktion auf Risiken und Gefahren | umbenannt |
| QB1.3 Reaktion auf Veränderungen/Destabilisierung | QB1.3 …Anzeichen einer Destabilisierung… | umbenannt |
| QB1.4 Erstgespräch und Betreuungsplanung | — | **entfällt** (war Erfindung) |
| — | QB1.4 Alltagsgestaltung + Aufrechterhaltung/Förderung sozialer Kontakte | **neu** (amtlich Teil von QB1, A–D!) |
| QB2.1–QB2.5 (Tagesstruktur, soz. Teilhabe, Kognition, Haushalt, psychosoz.) | aufgegangen in QB1.4 (Alltag) bzw. **gestrichen** | **umgebaut** — amtlich ist QB2 NICHT die Leistungsausführung, sondern „Sonstige Aspekte" (Freitext) |
| — | QB2.1 Zusammenarbeit mit An-/Zugehörigen | **neu** (amtlich, Freitext) |
| — | QB2.2 Gewalt/Vernachlässigung/Unterversorgung | **neu** (amtlich, Freitext) |
| QB4.1–QB4.4 (Angehörige, Gewalt, FeM, Autonomie) | teils → QB2.1/QB2.2; FeM/Autonomie **entfallen** | umgebaut |
| QB5.1 QM-Handbuch | QB3.1 Internes QM | konsolidiert |
| QB5.2 Personalqualifikation | QB3.3 (Teil) | konsolidiert |
| QB5.3 Verantwortliche Betreuungsleitung | QB3.3 Qualifikation/Aufgabenwahrnehmung verantw. Fachkraft | beibehalten |
| QB5.4 Hygieneplan | QB3.2 Hygiene | umnummeriert |
| QB5.5 Dienst-/Tourenplanung | QB3.3 (Frage 4 Zeit/Größe) | konsolidiert |
| QB5.6 Beschwerde-/Risikomanagement/Datenschutz | — | **entfällt** (kein eigener amtlicher Aspekt) |

---

## 3. Migrations-Hinweise (Versionierung)

1. **Kein In-place-Edit der `2026.1`.** Der Entwurf trägt bewusst die neue
   `version: "2026.2"`. Der Seed-Loader (`seed/seed_checklists.py`) ist idempotent
   über `(pruefteil, version)`: eine neue Version wird zusätzlich angelegt, die
   alte bleibt erhalten. `_update_active_flags` setzt automatisch die neueste
   Version (höchste `id`) je `pruefteil` auf `is_active=True` und deaktiviert
   ältere. **Laufende Assessments, die auf eine `checklist_version_id` der `2026.1`
   verweisen, bleiben damit intakt** — sie behalten ihre Aspekte/Items.
   *Voraussetzung:* Assessments referenzieren eine konkrete `version_id` (nicht
   nur `is_active`). Das ist zu verifizieren, bevor `2026.1` deaktiviert wird.

2. **Reihenfolge der Aktivierung.** Da Codes (`aspect_code`, `item_code`) zwischen
   alt und neu kollidieren (z. B. `QB2.2` bedeutet alt „Körperpflege", neu
   „beeinträchtigte Kognition"), darf NICHT über Code gemerged werden. Die
   Versionstrennung (eigene `version_id`) ist der saubere Schnitt.

3. **Roll-forward statt Migration einzelner Items.** Bestehende Assessments auf
   `2026.1` werden NICHT auf `2026.2` umgehängt (Antworten wären nicht 1:1
   übertragbar). Neue Assessments nach Stichtag verwenden `2026.2`. Optional ein
   Stichtagsdatum (`valid_from`) für die UI-Auswahl der Default-Version.

4. **Aktivierungs-Risiko `is_active`.** `_update_active_flags` aktiviert die
   höchste `id`. Wird `2026.2` geseedet, wird `2026.1` automatisch deaktiviert.
   Falls die UI/Logik aktive Versionen für laufende Assessments heranzieht, muss
   sichergestellt sein, dass laufende Assessments die historische Version weiter
   verwenden. **Empfehlung:** explizite `version_id`-Bindung am Assessment prüfen.

---

## 4. Im Datenmodell fehlende Felder (nur benannt, NICHT umgesetzt)

Bezug: `apps/backend/app/models/checklist.py`.

1. **Keine Bewertungsskala / kein „Bewertungstyp" je QB oder Aspekt.**
   Das Modell speichert nur Katalog-Struktur (Version/Aspect/Item), kein Feld für
   die Bewertungslogik. Amtlich gibt es aber **drei verschiedene** Bewertungsmodi:
   - **A/B/C/D** (QB1–QB3 in 1a; QB1 in 1b)
   - **kein Score / nur Freitext** (QB4 in 1a; QB2 in 1b)
   - **binär ja/nein** (QB5 in 1a; QB3 in 1b; bei 5.1/3.1 zusätzlich `t. n. z.`)
   → Es fehlt z. B. ein Feld `scoring_mode` (Enum: `abcd` / `freetext` / `binary`)
   auf Aspekt- oder QB-Ebene. Ohne dieses Feld kann das Antwort-/Auswertungs-UI
   nicht zwischen „benoteter" und „nicht benoteter" Erfassung unterscheiden.

2. **Keine „entfällt"-Option als strukturiertes Feld.** Jeder Aspekt hat amtlich
   eine „entfällt"-Option (z. B. QB3 nur bei Verordnung; QB1.1 nur bei
   Aufnahme/KH < 6 Monaten). Das Modell bildet diese Filter-/„entfällt"-Logik
   nicht ab (kein `is_optional` / `applicability_filter`).

3. **Keine „je-Maßnahme"-Instanziierung für QB3.1 (1a).** Amtlich entsteht je
   versorgter Person **pro verordneter HKP-Maßnahme** (1 von 31) eine eigene
   A/B/C/D-Bewertung mit gemeinsamem Leitfragen-Schema. Das aktuelle Modell kennt
   nur statische Items je Aspekt; eine n-fache Instanziierung (Maßnahme als
   Laufzeit-Dimension) fehlt. Im Entwurf provisorisch als 4 generische Items
   `QB3.1.1`–`QB3.1.4` + Maßnahmenliste im `help_text` abgebildet.

4. **`qb_key`-CheckConstraint auf `('QB1'..'QB5')`.** Passt für 1a (QB1–QB5) und
   1b (QB1–QB3). Würde die amtliche 1b-Bezeichnung jemals abweichende Schlüssel
   verlangen, müsste der Constraint angepasst werden — aktuell **kein Handlungsbedarf**.

5. **Keine Pflicht-Erläuterung bei „nein" (binäre Aspekte).** Amtlich ist zu jeder
   mit „nein" beantworteten QB5-/QB3(1b)-Frage eine Erläuterung verpflichtend.
   Das Modell kennt kein Feld, das diese bedingte Pflichtangabe markiert
   (gehört eher ins Antwort-/Assessment-Modell als in den Katalog).

6. **Keine Aggregations-/Einrichtungsebene (Prüfbogen B).** Amtlich werden die
   personenbezogenen QB-Ergebnisse auf Einrichtungsebene zusammengefasst
   (inkl. „Anzahl versorgte Personen" je Defizitstufe). Der genaue
   Aggregationsalgorithmus ist in den Quellen selbst **nicht belegt** (s. u.) —
   ein entsprechendes Feld/Konzept fehlt im Modell ebenfalls.

---

## 5. Offene Punkte

- **[?] Aggregationsregel über die Stichprobe** (1a) ist in der Wissensbasis NICHT
  belegt (Anlage 3 regelt nur die Bewertung je Aspekt). Wie A/B/C/D über Personen
  zum QB-/Veröffentlichungsergebnis aggregiert wird, bleibt offen (vermutlich
  Qualitätsdarstellungsvereinbarung § 115 Abs. 1a SGB XI). Betrifft sowohl Katalog
  als auch Modell.
- **[?] QB3.1 — maßnahmenspezifische Leitfrage 4** („Stand des Wissens") kommt
  nicht bei allen 31 Maßnahmen vor (z. B. 3.1.5 Blutzuckermessung nur 3 LF). Der
  Entwurf führt LF4 generisch; ob LF4 pro Maßnahme an/aus gehört, ist nur über die
  Volltexte (Anlage 1) klärbar — nicht aus den Extrakten.
- **[?] Verbatim-Wortlaut der Leitfragen.** Die Items sind „verbatim/nah" an der
  Wissensbasis formuliert; der exakte amtliche Wortlaut (Anlage 1, Prüfbogen A) lag
  nicht vor. Vor Produktivnutzung gegen den amtlichen Prüfbogen abzugleichen.
- **[?] „t. n. z."** (trifft nicht zu) ist nur bei 1a-QB5.1 / 1b-QB3.1 belegt; ob
  es bei Hygiene/Fachkraft fehlt oder nur nicht extrahiert wurde, ist unklar.
- **[?] Auftragsunabhängige Pflichtaspekte (1a).** Welche Aspekte „in jedem Fall"
  zu prüfen sind, ist im Prüfbogen gekennzeichnet (Anlage 1), nicht in den
  Extrakten. QB1 ist als auftragsunabhängig erkennbar; QB2/QB3 sind auftrags-/
  verordnungsabhängig. Ein entsprechendes Katalog-/Modellfeld fehlt.
- **[?] Informationsgrundlage je Aspekt** (QB1/QB2/QB4 in 1a; QB1/QB2 in 1b) ist in
  den Extrakten nicht als eigene Rubrik abgedruckt; die `evidence_hint`-Angaben sind
  aus dem Fließtext abgeleitet (in der Wissensbasis selbst als `[?]` markiert).
- **[?] Mapping-Verluste.** Inhaltlich wertvolle, aber amtlich nicht vorgesehene
  Alt-Aspekte (z. B. 1a-QB4.3 FeM, QB4.4 Autonomie, QB5.6 Beschwerde-/Datenschutz)
  entfallen im neuen Katalog. Falls als interne Self-Check-Items gewünscht, müssten
  sie außerhalb des amtlichen QPR-Katalogs (z. B. eigener „Zusatz"-Block) geführt
  werden — Entscheidung offen.
- **[?] 1b Kopfzeilen-/Titel-Diskrepanzen** in der Quelle (Kopfzeile „QPR ambulante
  Pflege Teil 1b", QB3-Titel Rahmen vs. TOC). Im Entwurf wurde die jeweils
  inhaltlich tragende Variante gewählt; amtliche Endfassung abzuwarten.
