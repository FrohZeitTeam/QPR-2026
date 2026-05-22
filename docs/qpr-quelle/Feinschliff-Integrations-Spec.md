# QPR-Feinschliff — Technische Integrations-Spezifikation

> **Zweck.** Baufertige, dateibezogene Spezifikation für den Feinschliff der QPR-MVP-Logik
> an die echte Wissensbasis (QPR-1a / QPR-1b). **Diese Datei ändert KEINEN Code.** Sie beschreibt,
> *was* sich *wo* ändern muss — als Vorbereitung der Umsetzung.
>
> **Quellen.** `docs/qpr-quelle/QPR-1a-Wissensbasis.md`, `docs/qpr-quelle/QPR-1b-Wissensbasis.md`.
> **Ist-Stand-Artefakte.** `readiness_service.py`, `models/checklist.py`, `models/readiness.py`,
> `mappe_slots.py`, `doc_requirements.py`, `document_generator.py`.
>
> **Treue-Hinweis.** Wo die Wissensbasis ausdrücklich `[?]` markiert (v. a. die **Aggregation über
> die Stichprobe**), wird hier *nicht* erfunden — solche Punkte landen als „offen" markiert im Modell
> und in „Offene Entscheidungen für den Nutzer".

---

## 0. Kern-Befund (warum überhaupt Feinschliff)

Die heutige MVP-Logik bildet ein **generisches 3-stufiges Ampel-/Score-Modell** ab
(`erfuellt`/`teilweise`/`offen`/`nicht_zutreffend` mit Gewichten 1.0/0.5/0.0 → Prozent → grün/gelb/rot).
Das ist **kein** QPR-Modell. Die echte QPR kennt:

- **A/B/C/D** je Aspekt (QB1–QB3, personenbezogen) mit „negative Folgen"-Logik (B = Doku-Mangel ohne Folgen, C = Risiko, D = eingetretene Folgen; **D nie allein wegen Doku**),
- **QB4** ohne Score (reiner Auffälligkeits-Freitext),
- **QB5** (1a) bzw. **QB3** (1b) **binär** erfüllt/nicht erfüllt + Abrechnungs-Ja/Nein,
- **Einwirkungs-/Auftragsfilter** (Aspekt entfällt, wenn nicht Auftrag / außerhalb Einwirkung),
- **Aggregation über eine Personenstichprobe** (die Quelle belegt nur „Anzahl versorgte Personen", **keinen Algorithmus** → offen).

Zusätzlich: erfundene `item_codes` (z. B. `QB1.1.1`, `QB1.2.5`, `QB5.6.4`), falsche **1b-Struktur**
(Code: „1b = QB1,2,4,5 / kein QB3"; korrekt: „1b = QB1,2 personenbezogen + QB3 einrichtungsbezogen").

**Wichtige Abgrenzung: Self-Assessment ≠ MD-Prüfung.** Unser Produkt ist ein *Vorbereitungs-Tool*.
Echte A/B/C/D-Bewertungen je versorgter Person über eine gezogene Stichprobe kann **nur der MD** vergeben
(er zieht die Stichprobe, sichtet Personen, führt Fachgespräche). Self-Assessment-tauglich ist:
**je Aspekt** eine Selbsteinschätzung „erfülle ich das strukturell / habe ich die Nachweise dafür?"
plus Dokumenten-Readiness. Das Modell muss diese Grenze explizit abbilden (Status-Wert `offen`/`unklar`
statt erfundener A/B/C/D-Aggregation).

---

## 1. Scoring-Modell-Umstellung (Ampel → A/B/C/D + binär + Freitext)

### 1.1 Soll-Bewertungstypen je QB (treu zur Wissensbasis)

| Prüfteil | QB | Bewertungstyp | Quelle |
|----------|----|---------------|--------|
| 1a | QB1 (1.1–1.3) | **A/B/C/D** + „entfällt" | 1a §3 QB1, §4.1 |
| 1a | QB2 (2.1–2.10) | **A/B/C/D** + „entfällt"; **Auftragsfilter** | 1a §3 QB2 Vorbem., §4.6 |
| 1a | QB3 (3.1.1–3.1.31, 3.2, 3.3) | **A/B/C/D** + „entfällt"; je verordneter Maßnahme | 1a §3 QB3 |
| 1a | QB4 (4.1–4.2) | **kein Score** — Freitext „Auffälligkeiten" + „entfällt" | 1a §4.4 |
| 1a | QB5 (5.1–5.3) | **binär** ja/nein (5.1 zusätzl. `t. n. z.`) | 1a §4.7 |
| 1a | Abrechnung | **binär** ja/nein + Freitext (Bagatellausnahme) | 1a §4.5 |
| 1b | QB1 (1.1–1.4) | **A/B/C/D** + „entfällt" | 1b §3.1, §4.1 |
| 1b | QB2 (2.1–2.2) | **kein Score** — Freitext + „entfällt" | 1b §3.2, §4.2 |
| 1b | QB3 (3.1–3.3) | **binär** ja/nein (3.1 zusätzl. `t. n. z.`) | 1b §3.3, §4.5 |
| 1b | Abrechnung | **binär** ja/nein + Freitext | 1b §4.3 |

> **Achtung Namenskollision:** „QB3" bedeutet in 1a *ärztlich verordnete Leistungen* (A/B/C/D),
> in 1b *einrichtungsbezogen / QM+Hygiene* (binär). Der `bewertungstyp` darf daher **nicht** allein
> aus `qb_key` abgeleitet werden, sondern muss am Aspekt/QB-pro-Prüfteil hängen (siehe 1.4).

### 1.2 Neue Answer-Status-Enum

**Heute** (`models/readiness.py:27`): `('erfuellt','teilweise','offen','nicht_zutreffend')`.

**Soll** — drei disjunkte Wertebereiche, je nach Bewertungstyp des Items/Aspekts:

```
# A/B/C/D-Aspekte (QB1–QB3/1a, QB1/1b)
'A'              # keine Auffälligkeiten/Defizite
'B'              # Auffälligkeit ohne Risiko/Folgen (oft Doku-Mangel)
'C'              # Defizit mit Risiko negativer Folgen
'D'              # Defizit mit eingetretenen negativen Folgen
'entfaellt'      # Aspekt nicht einschlägig (Auftrags-/Einwirkungsfilter, 6-Monats-Filter etc.)
'offen'          # noch nicht selbst eingeschätzt / nur MD kann final bewerten

# binäre Aspekte (QB5/1a, QB3/1b, Abrechnung)
'ja'             # Anforderung erfüllt
'nein'           # Anforderung nicht erfüllt
'tnz'            # trifft nicht zu (nur dort, wo die Quelle 't. n. z.' kennt: 5.1/1a, 3.1/1b)
'offen'

# QB4/1a, QB2/1b → KEIN Status; nur Freitext (note) + 'entfaellt' + 'offen'
```

**Migrationsbrücke (Alt→Neu, nur für Anzeige/Backfill, NICHT automatisch als Self-Assessment werten):**
`erfuellt→A` ist fachlich *nicht* sauber (A heißt „keine Auffälligkeiten", nicht „Nachweis vorhanden").
Empfehlung: Alt-Assessments **unberührt** lassen (eigene `checklist_version`, siehe §6) und in der UI als
„Altes Modell (vor QPR-2026-Feinschliff)" kennzeichnen. Kein In-Place-Remapping der Status-Strings.

### 1.3 Datenmodell-Änderungen

**`models/readiness.py` — `ReadinessAnswer`:**
- `status`: CHECK-Constraint `_ANSWER_STATUS` auf die neue Vereinigungsmenge erweitern
  (`'A','B','C','D','entfaellt','offen','ja','nein','tnz'`). Die *Gültigkeit pro Item* (nur A–D
  vs. nur ja/nein) wird auf Service-Ebene gegen den `bewertungstyp` des Aspekts geprüft (DB-Constraint
  kann das nicht, da typabhängig).
- **Neues Feld** `evidence_state: str | None` (oder Bool `doku_only`) — bildet die **„D nie nur wegen Doku"-Regel**
  ab (1a §4.3 / 1b §4.1, S.84/277): unterscheidet „Doku fehlt" von „Versorgung mangelhaft". Empfohlen:
  `evidence_state ∈ ('doku_fehlt','versorgung_mangelhaft','beides','na')`. Der Service verbietet `D`,
  wenn `evidence_state == 'doku_fehlt'` (dann max. `B`). Self-Assessment kann hier nur Hinweise geben.
- **Neues Feld** `qb4_text: nullable` ist nicht nötig — QB4/QB2-Freitext lebt im bestehenden `note`.

**`models/checklist.py` — `ChecklistAspect`:**
- **Neues Feld** `bewertungstyp: str` ∈ `('ABCD','binaer','freitext')` — pro Aspekt, da QB-Key allein
  mehrdeutig (siehe 1.1-Warnung). Quelle der Wahrheit für die Bewertungslogik.
- **Neues Feld** `auftragsabhaengig: bool` (Default False) — kennzeichnet Aspekte, die nur bei
  Auftragsbestandteil zu bewerten sind (gesamtes QB2/1a; 1a §3 QB2 Vorbem.). QB1/1a sind
  *auftragsunabhängige Pflichtaspekte* (False). Default-Status für solche Aspekte ohne Auftrag = `entfaellt`.
- **Neues Feld** `filter_hinweis: str | None` — z. B. „nur bei Aufnahme/KH ≤ 6 Monate" (1.1),
  „nur bei verordneter Maßnahme" (QB3). Reiner UI-Hinweis, keine Logik.
- `_QB_KEYS`-Constraint (`models/checklist.py:29`): bleibt `('QB1'..'QB5')`. **Aber** für 1b muss
  `QB3` als einrichtungsbezogen interpretierbar sein (siehe §4). Kein Schema-Zwang nötig, da `qb_key`
  pro Version vergeben wird.

**`models/checklist.py` — `ChecklistItem`:**
- Item-Ebene bleibt, aber die *Bewertung* wandert konzeptionell auf **Aspekt-Ebene** (QPR bewertet je
  Aspekt, nicht je Leitfrage). Items = Leitfragen/Self-Check-Kriterien, die die Selbsteinschätzung des
  Aspekts *stützen*, aber nicht einzeln A–D tragen. → Entscheidung nötig (siehe §7): Bewertung an
  `ReadinessAnswer.aspect_id` statt `item_id` hängen, oder Items als reine Self-Check-Punkte unter dem
  Aspekt belassen und den **Aspekt-Status** separat führen. **Empfehlung:** Bewertung auf Aspekt-Ebene
  (neue Antwort-Granularität), Items bleiben Self-Check-Hilfen.

### 1.4 Auswirkung auf `compute_scores` (`readiness_service.py:38`)

Die heutige Funktion (Gewichte 1.0/0.5/0.0, Mittelwert → Ampel) wird ersetzt durch eine
**typ-bewusste Aggregation je QB**, die *keine* erfundene Prozentzahl über A–D bildet:

- **A/B/C/D-QBs:** Pro Aspekt den Status sammeln. **Keine** Mittelung zu einer Note (Quelle belegt
  keinen Algorithmus, §4.8/`[?]`). Stattdessen **Verteilungs-/Worst-Case-Darstellung:**
  `{ "counts": {"A":n,"B":n,"C":n,"D":n,"entfaellt":n,"offen":n}, "worst": "D|C|B|A|offen", "vollstaendig": bool }`.
  „worst" = schlechtester vergebener Status (handlungsleitend), `vollstaendig` = keine `offen`.
- **binäre QBs:** `{ "ja":n, "nein":n, "tnz":n, "offen":n, "alle_ja": bool }`.
- **Freitext-QBs (QB4/1a, QB2/1b):** kein Score; nur „X Auffälligkeiten dokumentiert / Y entfällt / Z offen".
- **Gesamt:** *kein* einzelner `overall_score`. Stattdessen eine **Readiness-Sicht**:
  „Aspekte mit C/D", „binäre Anforderungen mit nein", „offene Aspekte". Optional **eigener** (klar als
  produkt-intern gekennzeichneter) Prozent „Self-Assessment-Fortschritt" = beantwortete / zu bewertende
  Aspekte — **nicht** als Qualitätsnote framen.

`_ampel()` (`readiness_service.py:30`) und `_WEIGHTS` (`:22`) entfallen bzw. werden ersetzt. Die
Settings `readiness_green_threshold`/`readiness_yellow_threshold` werden obsolet (nur noch ggf. für den
Fortschritts-Indikator; in `core/settings` als deprecated markieren).

### 1.5 Auswirkung auf `build_gaps` (`readiness_service.py:164`)

Heute: Lücke = `status in ('offen','teilweise') or None`. **Soll** — typ-abhängig:
- A/B/C/D-Aspekte: Lücke, wenn Status `C`, `D` oder `offen` (B = Hinweis, kein Blocker, aber anzeigbar).
- binäre Aspekte: Lücke, wenn `nein` oder `offen`.
- Freitext-Aspekte: keine „Lücke" im Score-Sinn; nur „offen/nicht bearbeitet".
- `entfaellt` und `ja`/`A` sind nie Lücke.
- Zusätzlich ausgeben: `bewertungstyp`, `evidence_state` (für die D-Warnung „D nur mit Zusatz-Evidenz").

### 1.6 Frontend (Ampel → A–D)

- Status-Auswahl je Aspekt: A/B/C/D-Buttons (Farbskala A grün … D rot) **oder** ja/nein/tnz **oder**
  Freitextfeld — gesteuert durch `aspect.bewertungstyp`.
- QB4/1a + QB2/1b: nur Textarea „Auffälligkeiten" + „entfällt"-Checkbox, **keine** Bewertungsbuttons.
- „entfällt"-Checkbox überall; bei `auftragsabhaengig`-Aspekten prominent + Default.
- Bei Auswahl `D`: Pflicht-Hinweis/Abfrage „liegen über fehlende Doku hinaus weitere Feststellungen vor?"
  (`evidence_state`) — bildet 1a §4.3 ab.
- QB-Kachel zeigt Verteilung (z. B. „2× C, 1× D, 3× A, 1× offen") statt Prozent-Ampel.
- Deutlicher Disclaimer: „Selbsteinschätzung — die verbindliche A–D-Bewertung erfolgt durch den MD über
  eine Personenstichprobe."

### 1.7 Self-Assessment-tauglich vs. nur MD

| Bewertbar durch Dienst (Self-Assessment) | Nur MD |
|------------------------------------------|--------|
| QB5/1a, QB3/1b (binär, einrichtungsbezogen): QM, Hygiene, Quali Leitung — Dienst kennt Fakten | Personenbezogene A–D je gezogener Person (QB1–QB3/1a, QB1/1b) — Stichprobe + Hausbesuch + Fachgespräch |
| Abrechnung (ja/nein) strukturell | Aggregation A–D über die Stichprobe (§4.8 `[?]`) |
| Dokumenten-/Nachweis-Readiness je Aspekt (gibt es Anamnese-/Risikobogen/Planung?) | „negative Folgen"-Einstufung C vs. D im Einzelfall |
| QB4/QB2-Freitext (hat der Dienst Prozesse/Schulungen?) | |

→ Im Modell: personenbezogene A–D-Aspekte sind im Self-Assessment **als Vorbereitungs-Selbstcheck**
(„habe ich Struktur+Nachweise dafür?") angelegt, Default `offen`, mit klarer Kennzeichnung
`self_assessable=False` für die finale Bewertung. **Neues Aspekt-Flag** `md_only: bool` möglich.

---

## 2. `item_codes`-Angleichung der Slots (erfundene → offizielle Codes)

**Befund.** `mappe_slots.py` und `doc_requirements.py` referenzieren **erfundene** Codes:
`QB1.1.1`, `QB1.2.5`, `QB1.3.4`, `QB1.4.1`, `QB3.6.2`, `QB4.4.4`, `QB5.6.4` usw. existieren in der
Wissensbasis **nicht**. Offiziell sind nur:

- **1a:** QB1 `1.1`/`1.2`/`1.3`; QB2 `2.1`–`2.10`; QB3 `3.1.1`–`3.1.31`, `3.2`, `3.3`; QB4 `4.1`/`4.2`;
  QB5 `5.1`/`5.2`/`5.3` (mit Prüffragen `5.1 F1..F5` etc.).
- **1b:** QB1 `1.1`–`1.4`; QB2 `2.1`/`2.2`; QB3 `3.1`/`3.2`/`3.3`.

Es gibt **keine** Leitfragen-Nummerierung wie „1.2.5". Aspekt-Code = `<QB>.<Aspekt>`; Leitfragen sind
*innerhalb* des Aspekts unnummeriert (bzw. „Leitfrage 1..n"). Empfohlene Code-Konvention:
`A1a-2.6` (Aspekt) bzw. `A1a-2.6-LF2` (Leitfrage) — eindeutig pro Prüfteil.

### 2.1 Soll-Mapping `slot_key → offizielle Aspekt-Codes`

> Ein Slot belegt fachlich oft Aspekte **beider** Prüfteile. Spalte gibt den/die Aspekt(e) an, auf
> die der Slot inhaltlich einzahlt; Slot-Codes sollten als Mehrfach-Bezug (1a/1b getrennt) geführt werden.

| slot_key | heute (erfunden) | Soll — 1a | Soll — 1b |
|----------|------------------|-----------|-----------|
| qb1.aufnahmebogen | QB1.1.1 | 1a-1.1 | 1b-1.1 |
| qb1.stammblatt | QB1.1.1 | 1a-1.1 | 1b-1.1 |
| qb1.einwilligung | QB1.1.4, QB5.6.4 | (kein Aspekt — Einwilligung = Prüf-*Voraussetzung* §114a; QB5.x DSGVO existiert nicht) | (dito) |
| qb1.anamnese | QB1.1.3, QB1.4.1 | 1a-1.1 (Aufnahme) | 1b-1.1, 1b-1.4 |
| qb1.risikoassessment | QB1.2.1–2.4 | 1a-1.2 (Risiken/Gefahren) | 1b-1.2 |
| qb1.sturzprotokoll | QB1.3.4 | 1a-1.2 (Folge eines Risikos) | 1b-1.2 |
| qb2.leistungsvertrag | QB2.2.1 | (Vertrag = Auftragsgrundlage QB2 allg.) → 1a-2.* | 1b-1.* (Auftragsbezug) |
| qb2.leistungsnachweis | QB2.1.2, 2.2.1, 2.3.1 | 1a-2.5/2.6/2.7 (je nach Leistung) + Abrechnung | 1b-1.4 + Abrechnung |
| qb2.pflegeplanung | QB1.4.2, QB1.2.5 | 1a-2.* (Maßnahmenplanung quer) | 1b-1.4 |
| qb3.medikamentenplan | QB3.1.1/3.1.2 | **1a-3.1.21** (Medikamente) | — (QB3/1b ≠ HKP) |
| qb3.wunddokumentation | QB3.2.1/3.2.2 | **1a-3.1.27/3.1.28** (akute/chron. Wunde) | — |
| qb3.schmerzprotokoll | QB3.3.1–3 | (kein eigener HKP-Aspekt; Schmerz quer zu QB2/QB3) | — |
| qb3.vitalwertprotokoll | QB3.6.1/6.2 | **1a-3.1.4** (RR), **3.1.5** (BZ), **3.1.6** (interst. Glukose) | — |
| qb3.behandlungspflege_nachweis | QB3.7.1, 3.4.2 | 1a-3.1.* (Sammelnachweis, kein einzelner Code) + Abrechnung | — |
| qb3.arztkommunikation | QB3.7.2/7.3 | 1a-3.* LF „Bedarfs-Kommunikation mit Arzt" (QB3-Querschnitt) | — |
| qb3.aerztl_verordnungen | QB3.1.1, 3.7.3 | 1a-3.* (Verordnung = Prüfgrundlage je Maßnahme) | — |
| qb4.gewaltschutzkonzept | QB4.2.2, 4.4.2, 4.4.4 | **1a-4.2** (Gewalt/Vernachlässigung) | **1b-2.2** |
| qb4.fem_dokumentation | QB4.3.1–3 | (FEM = Anlassprüfungs-Trigger / §1831 BGB; **kein** QB4-Aspekt 4.3) → 1a-4.2 als Beratungsanlass | 1b-2.2 |
| qb4.meldeprotokoll_gewalt | QB4.2.3/2.4 | **1a-4.2** | **1b-2.2** |
| qb4.angehoerigen_protokoll | QB4.1.1–3 | **1a-4.1** (Zusammenarbeit An-/Zugehörige) | **1b-2.1** |
| qb4.schulung_gewaltpraevention | QB4.2.1, 4.4.3 | 1a-4.2 (+ QB5.1/5.3 Personal) | 1b-2.2 (+ 1b-3.3) |
| qb5.qm_handbuch | QB5.1.1/1.3 | **1a-5.1** | **1b-3.1** |
| qb5.audit_protokolle | QB5.1.2/1.3 | **1a-5.1** | **1b-3.1** |
| qb5.fortbildungsplan | QB5.2.2 | **1a-5.3** (Quali/Aufgabenwahrnehmung) | **1b-3.3** |
| qb5.fortbildungsnachweise | QB5.2.3, 5.4.2 | **1a-5.3** | **1b-3.3** |
| qb5.personalakten_quali | QB5.2.1, 5.3.1 | **1a-5.3** | **1b-3.3** |
| qb5.einarbeitungskonzept | QB5.2.4 | **1a-5.3** | **1b-3.3** |
| qb5.qualifikationsmatrix | QB5.2.1, 5.5.1 | **1a-5.3** | **1b-3.3** |
| qb5.stellenbeschreibung | QB5.3.1/3.3 | **1a-5.3** | **1b-3.3** |
| qb5.organigramm | QB5.3.1 | **1a-5.3** | **1b-3.3** |
| qb5.bestellung_leitung | QB5.3.1 | **1a-5.3** (F1 Quali) | **1b-3.3** (F1) |
| qb5.vertretungsregelung | QB5.3.3, 5.5.2 | **1a-5.3** | **1b-3.3** |
| qb5.hygieneplan | QB5.4.1 | **1a-5.2** (F1/F2) | **1b-3.2** (F1/F2) |
| qb5.desinfektionsplan | QB5.4.1/4.3 | **1a-5.2** | **1b-3.2** |
| qb5.hygiene_begehung | QB5.4.3 | **1a-5.2** (F4 Überprüfung) | **1b-3.2** (F4) |
| qb5.dienst_tourenplan | QB5.5.1–3 | **1a-5.3** (F4/F6 Zeit/Dienstplanung) | **1b-3.3** (F4) |
| qb5.beschwerdemanagement | QB5.6.1/6.2 | **1a-5.1** (QM-Bestandteil; **kein** Aspekt 5.6) | **1b-3.1** |
| qb5.risikomanagement_konzept | QB5.6.3 | **1a-5.1** (QM) | **1b-3.1** |
| qb5.cirs | QB5.6.3 | **1a-5.1** | **1b-3.1** |
| qb5.datenschutzkonzept | QB5.6.4 | (**kein** QPR-Aspekt — DSGVO/§114a-Voraussetzung; eigener „Compliance"-Bereich) | (dito) |
| qb5.notfallplan | QB1.3.1 | 1a-1.2 (Risiken) / 1a-5.1 (QM) | 1b-1.2 / 1b-3.1 |
| qb5.verfahrensanweisung_sop | QB5.1.1 | **1a-5.1** (QM-Methoden) | **1b-3.1** |

**Konsequenz für die Implementierung:**
- `SlotDef.item_codes` (`mappe_slots.py:36`) auf obige offizielle Aspekt-Codes umstellen
  (Tupel; pro Prüfteil getrennte Felder erwägen, z. B. `aspect_codes_1a` / `aspect_codes_1b`).
- `norm=`-Felder in `doc_requirements.py` (z. B. `norm="QB1.2.5"`, `norm="QB3.6.2"`, `norm="QB4.3.3"`)
  auf reale Codes oder echte Gesetzes-/Standardbezüge (DNQP, §-Norm) korrigieren.
- Mehrere Slots ohne sauberen Einzel-Aspekt (Datenschutz, Einwilligung) → **neuer interner Pseudo-Bereich**
  „Compliance/Voraussetzungen" statt erfundenem QB5.6.x; nicht als QPR-Aspekt ausgeben.

---

## 3. `doc_requirements` vs. offizielle Kriterien (wo nachschärfen)

Pro betroffenem Slot kurz — `text`/`pn`/`norm` in `doc_requirements.py`:

- **qb1.risikoassessment** — *passt gut* (validierte Instrumente, Score, Maßnahmen, pn). Nur `norm="QB1.2"`/`QB1.2.5`
  auf `1a-1.2`/`1b-1.2` korrigieren. **Nachschärfen:** Die echte QPR betont „**offenkundige** Risiken ohne
  gesonderte Assessmentschritte" (1a §3 QB1.2). Hinweis ergänzen, dass formale Assessments hilfreich, aber
  nicht zwingend Prüfgegenstand sind.
- **qb1.anamnese / qb1.aufnahmebogen** — *passt*. Aufnahmemanagement hat **6-Monats-Filter** (1.1) — als
  `filter_hinweis` am Aspekt, nicht im Doc-Requirement. `norm`-Codes korrigieren.
- **qb2.pflegeplanung** — *passt fachlich* (PESR, Evaluation). **Nachschärfen:** Die zentrale
  **Doku-Defizit-Regel** (vollständiges Fehlen der Maßnahmenplanung = Defizit; lückenhaft + andere Quelle = B)
  ist hier *nicht* abgebildet — als Kriterium/Hinweis ergänzen (1a §2.3 / 1b §2.3).
- **qb2.leistungsvertrag** — `norm="§ 120/§ 72 SGB XI"` ok; **1b-Hinweis** „§-45b/§-53b statt HKP" ist
  *teilweise irreführend* (1b-Stichprobe = **§ 36 SGB XI Pflegesachleistung**, nicht §45b — §45b ist sogar
  *ausgeschlossen*, 1b §1.3). Korrigieren.
- **qb3.\*** (Medikamente/Wunde/Vitalwerte/BZ) — *passt für 1a*; aber QB3 wird **je verordneter Maßnahme**
  geprüft (3.1.21/3.1.27/3.1.28/3.1.4/3.1.5). Requirements sollten den **QB3-Querschnitt** abbilden:
  (a) Übereinstimmung mit Verordnung, (b) fachgerecht/Stand des Wissens, (c) Parameterbeobachtung,
  (d) **Arzt-Bedarfskommunikation**, (e) **Qualifikation §132a Abs.4** (1a §3 QB3 Schema). Punkt (d)/(e)
  fehlen teils. **qb3.\* sind 1a-only** — in 1b ausblenden (heute korrekt via `_ONLY_1A`).
- **qb4.gewaltschutzkonzept / qb4.fem_dokumentation** — *gut* (§1831 BGB, §47 SGB XI, Alternativenprüfung).
  **Wichtig:** QB4 ist in der QPR **Beratungs-/Freitext-Bereich ohne Score** — Requirements bleiben als
  *Self-Check-Maßstab* sinnvoll, dürfen aber nicht als „erfüllt/Defizit-Bewertung" framen.
- **qb5.hygieneplan / desinfektionsplan** — *passt* (KRINKO/RKI, §36 IfSG). **Nachschärfen:** binäre
  Prüffrage-Struktur (5.2 F1–F4 / 1b 3.2 F1–F4) als Self-Check-Items spiegeln. „chirurg. Händedesinf. entfällt
  bei 1b" ist plausibel, aber als `[?]` markieren (nicht aus Quelle belegt).
- **qb5.qm_handbuch / audit / risikomanagement / cirs / beschwerde** — alle auf **5.1 (1a)** / **3.1 (1b)**
  bündeln. Beschwerdemanagement/CIRS sind QM-Bestandteile, **keine** eigenen Aspekte → `norm` korrigieren
  (kein „QB5.6.x").
- **qb5.personalakten/qualimatrix/stellenbeschr./fortbildung/dienstplan/bestellung/vertretung** — alle auf
  **5.3 (1a)** / **3.3 (1b)** (Quali + Aufgabenwahrnehmung verantwortliche Fachperson). **Nachschärfen:**
  reale Prüffragen 5.3 F1–F6 spiegeln (Quali, SV-Pflicht Leitung+Stellv., **genügend Zeit**, fachgerechte
  Planung/Durchführung/Evaluation, Dienstplanung an Bedarf). „460 UE / 173 UE" sind nicht aus QPR, sondern
  aus §71/§53b-RL — `norm` ok, aber als externe Norm kennzeichnen.
- **qb5.datenschutzkonzept / qb1.einwilligung** — kein QPR-Aspekt (DSGVO/§114a-Voraussetzung). Als
  „Compliance" führen; Requirements inhaltlich gut, nur QPR-`norm`-Codes entfernen.

---

## 4. Prüfteil-1b-Korrektur (Code: „1b=QB1,2,4,5/kein QB3" → „1b=QB1,2 + QB3 einrichtungsbezogen")

**Befund.** Der Code behandelt QB3 als „nur 1a" (`_ONLY_1A` in `mappe_slots.py`) und ordnet QB4+QB5 beiden
Prüfteilen zu. Korrekt nach 1b-Wissensbasis (§1.4):

- **1b kennt nur QB1, QB2, QB3.**
- **1b-QB1** = personenbezogen, A–D, **Aspekte 1.1–1.4** (1.4 = Alltagsgestaltung; **gibt es in 1a nicht als QB1-Aspekt**).
- **1b-QB2** = personenbezogen, **Freitext** (2.1 Angehörige, 2.2 Gewalt) — entspricht inhaltlich **1a-QB4**.
- **1b-QB3** = **einrichtungsbezogen**, binär (QM/Hygiene/Quali) — entspricht inhaltlich **1a-QB5**.

Also: **1b hat kein „QB3 = HKP"** (das ist 1a) und **kein QB4/QB5** als eigene Labels. Was der Code heute
unter `QB4`/`QB5` *für 1b* führt, gehört bei 1b unter **QB2** bzw. **QB3**.

**Konkrete Änderungen:**

1. **`mappe_slots.py` Slot-Zuordnung:**
   - QB3-HKP-Slots (`qb3.*`) bleiben `_ONLY_1A` — **korrekt** (HKP ist 1a-only). ✔
   - **Aber:** Die *QB-Beschriftung* der einrichtungsbezogenen Slots muss prüfteilabhängig sein. Heute
     tragen QM/Hygiene-Slots `qb_key="QB5"`. Für **1b** müssen sie als **QB3** erscheinen, für 1a als QB5.
     → `SlotDef.qb_key` reicht nicht; einführen: `qb_key_by_pruefteil` oder Mapping-Funktion
     `display_qb(slot, pruefteil)` (z. B. 1a:QB5→1b:QB3, 1a:QB4→1b:QB2).
   - Die QB4-Slots (`qb4.*`, Gewalt/Angehörige) müssen bei 1b unter **QB2** laufen.
2. **`mappe_slots._EXPECTED_QBS` / QB-Title-Map (`_QB_TITLE`):** Im aktuellen Code nicht vorhanden
   (Datei hat keine `_EXPECTED_QBS`/`_QB_TITLE`-Konstanten — diese existieren ggf. anderswo, z. B. in einem
   `pruefungsmappe`-Service/Export). **Suchen & angleichen:** überall, wo QB-Titel/erwartete QB-Liste je
   Prüfteil hartkodiert sind, muss 1b = {QB1, QB2, QB3} mit den korrekten Titeln gelten:
   - 1b-QB1: „Unabhängig und abhängig von vereinbarten Leistungen zu prüfende Qualitätsaspekte"
   - 1b-QB2: „Sonstige Qualitätsaspekte in der personenbezogenen Prüfung"
   - 1b-QB3: „Einrichtungsbezogene Qualitätsaspekte (Qualitätsmanagement und Hygiene)"
3. **`document_generator.py` `qb_key` der Templates:** Templates tragen feste `qb_key` (z. B. Hygieneplan
   `QB5`, Gewaltschutz `QB4`). Das ist die **1a-Sicht**. Beim Einsortieren in eine **1b-Mappe** muss
   die Anzeige-/Ordnerzuordnung über die Prüfteil-Mapping-Funktion laufen (QB5→QB3, QB4→QB2). Entweder
   `qb_key` neutralisieren (z. B. `mappe_section`-Schlüssel) oder beim Export umrechnen. **Empfehlung:**
   eine zentrale `qb_display(qb_key, pruefteil)`-Funktion in `mappe_slots.py`, die Generator/Export/Coverage
   konsistent nutzen.
4. **Pruefungsmappe / QB-Ordner (Export-ZIP-Struktur):** Wo Ordner nach `qb_key` angelegt werden, für 1b
   die umgerechneten QB-Nummern verwenden, sonst entstehen für 1b „QB4/QB5"-Ordner, die es offiziell nicht gibt.
5. **Aspekt-Katalog (neu, §6):** Für 1b einen **eigenen** Aspekt-Satz seeden: QB1(1.1–1.4), QB2(2.1–2.2),
   QB3(3.1–3.3). Nicht die 1a-Aspekte recyceln (1b-1.4 Alltagsgestaltung hat kein 1a-QB1-Pendant; 1b-QB1
   bündelt „unabhängig **und** abhängig").

> **Hinweis:** Der gelesene `mappe_slots.py` enthält **keine** `_EXPECTED_QBS`/`_QB_TITLE`/`_QB_KEYS`-1b-Logik.
> Vor Umsetzung per Grep prüfen, wo diese Begriffe tatsächlich liegen (vermutlich `pruefungsmappe`-Export-
> Service, Coverage-Frontend, oder `checklist`-Seed). Diese Stellen sind die echten Änderungspunkte zu §4.

---

## 5. Template-/Rechtsbezug-Abgleich (welches Dokument belegt welchen Aspekt)

Mapping **Template → offizieller QB-Aspekt** (über `slot_key_for_template` + §2-Tabelle). Spalte
„Rechtsbezug nachziehen" markiert, wo Inhalte/`norm` zu korrigieren sind.

| Template (REGISTRY id) | Belegt Aspekt 1a | Belegt Aspekt 1b | Rechtsbezug nachziehen |
|------------------------|------------------|------------------|------------------------|
| aufnahmebogen, stammblatt, pflegeanamnese | 1a-1.1 | 1b-1.1 | 6-Monats-Filter dokumentieren |
| risikoassessment_bogen, sturzprotokoll | 1a-1.2 | 1b-1.2 | „offenkundige Risiken" klarstellen |
| pflegeplanung, leistungsnachweis | 1a-2.* | 1b-1.4 | Doku-Defizit-Regel ergänzen |
| leistungsvertrag | 1a-2.* (Auftrag) | 1b-1.* (Auftrag) | 1b: §36 SGB XI, **nicht** §45b |
| medikamentenplan | **1a-3.1.21** | — | §132a Abs.4 Quali + Arzt-Komm. |
| wunddokumentation | **1a-3.1.27/3.1.28** | — | DNQP chron. Wunde ✔ |
| vitalwertprotokoll | **1a-3.1.4/3.1.5/3.1.6** | — | Verordnungsbezug betonen |
| schmerzprotokoll | 1a-2.*/QB3-Querschnitt | — | kein eigener HKP-Code |
| behandlungspflege_leistungsnachweis, arzt_kommunikationsblatt | 1a-3.* (Querschnitt) | — | Arzt-Bedarfskommunikation = QB3-LF2 |
| gewaltschutzkonzept, meldeprotokoll_gewalt | **1a-4.2** | **1b-2.2** | §47 SGB XI Abs.3, §§223 StGB ✔; **kein Score (Freitext)** |
| fem_dokumentation | (1a-4.2 / Anlasstrigger) | 1b-2.2 | §1831 BGB ✔; FEM ist Anlassprüfungsthema |
| angehoerigen_kommunikationsprotokoll | **1a-4.1** | **1b-2.1** | „keine Defizitsuche" (Freitext) |
| qm_handbuch, verfahrensanweisung_sop, risikomanagement_konzept, cirs_meldebogen, beschwerdeformular | **1a-5.1** | **1b-3.1** | §§112/113 SGB XI; binär ja/nein |
| hygieneplan, desinfektionsplan | **1a-5.2** | **1b-3.2** | §36 IfSG / KRINKO ✔; binär |
| fortbildungsplan, fortbildungsnachweis_register, qualifikationsmatrix, stellenbeschreibung, organigramm, einarbeitungskonzept, dienst_tourenplan | **1a-5.3** | **1b-3.3** | §71/§113 SGB XI; binär; reale Prüffragen 5.3/3.3 |
| einwilligungsdokument, datenschutzkonzept | (Compliance/§114a, **kein** QPR-Aspekt) | (dito) | DSGVO/SGB X; nicht als QB ausgeben |

**Inhaltlich nachzuziehen (Prioritäten):**
1. QB3-Templates (1a): Arzt-Bedarfskommunikation + Qualifikationsnachweis §132a Abs.4 als feste Abschnitte.
2. 1b-Spezifika: Leistungsvertrag/Requirements von §45b auf §36 SGB XI; QM/Hygiene-Templates für 1b unter
   QB3 statt QB5 ausgeben.
3. QB4/QB2-Beratungscharakter (kein Score) in der UI/Doku der betroffenen Templates klarstellen.

---

## 6. Migrationsplan, Reihenfolge, Tests, Risiken

### 6.1 Katalog-Neuversionierung (Alt-Assessments unberührt)

- **Neue `checklist_version`** je Prüfteil anlegen (z. B. `2026.1-feinschliff`), `is_active=True`;
  alte Version auf `is_active=False`. Bestehende `readiness_assessments` zeigen via `version_id` weiter
  auf die **alte** Version → ihre Antworten/Status bleiben gültig und unverändert (alte Enum-Werte werden
  weiter akzeptiert, daher CHECK-Constraint nur **erweitern**, nie verengen).
- Neue Assessments verwenden automatisch die aktive neue Version (`get_active_assessment`/Create-Pfad).
- Aspekt-Seed je Prüfteil mit `bewertungstyp`, `auftragsabhaengig`, `filter_hinweis`, `md_only`,
  offiziellen `aspect_code`s.

### 6.2 Reihenfolge der Code-Änderungen

1. **Migration (additiv):** neue Spalten `ChecklistAspect.bewertungstyp/auftragsabhaengig/filter_hinweis/md_only`,
   `ReadinessAnswer.evidence_state`; `_ANSWER_STATUS`-CHECK **erweitern**. (Keine Daten löschen.)
2. **Katalog-Seed** der neuen `checklist_version` (1a + 1b) mit korrekten Aspekt-Codes.
3. **`mappe_slots.py`:** `item_codes`→offizielle Codes (§2), `qb_display(qb_key, pruefteil)`-Mapping (§4),
   ggf. `aspect_codes_1a/1b`.
4. **`doc_requirements.py`:** `norm`-Korrekturen + fachliche Nachschärfungen (§3).
5. **`document_generator.py`:** QB-Anzeige je Prüfteil über `qb_display`; QB3-Template-Inhalte (§5).
6. **`readiness_service.py`:** `compute_scores` (typ-bewusst, §1.4), `build_gaps` (§1.5), `_ampel`/`_WEIGHTS` raus.
7. **Export/Pruefungsmappe (Grep-Fund aus §4):** QB-Ordner/Titel je Prüfteil.
8. **Frontend:** A–D/binär/Freitext-Eingabe je `bewertungstyp`, Disclaimer, Verteilungs-Anzeige (§1.6).

### 6.3 Test-/Verifikationsstrategie

- **Unit (rein, kein DB):** `compute_scores` neu — Fälle: alle A; gemischt mit C/D; `entfaellt`; `offen`;
  binär alle-ja vs. ein-nein; Freitext-QB ohne Score; „worst"-Ermittlung; D-mit-`evidence_state='doku_fehlt'`
  → muss als unzulässig/Hinweis behandelt werden.
- **Unit:** `build_gaps` je Bewertungstyp (B ist kein Blocker; C/D/nein/offen sind Lücken).
- **Katalog-Konsistenztest:** jeder `slot.item_codes`/`aspect_codes` referenziert einen real existierenden
  Aspekt-Code im Seed (kein erfundener Code mehr) — automatisierter Abgleich Seed ↔ mappe_slots ↔ doc_requirements.
- **1b-Strukturtest:** `slots_for_pruefteil('1b')` ergibt **keine** HKP-Slots; QM/Hygiene/Gewalt erscheinen
  unter QB3/QB2 (nicht QB4/QB5); QB-Ordner-Export für 1b enthält nur QB1/QB2/QB3.
- **Migrations-Test:** Alt-Assessment mit `status='erfuellt'` lädt weiterhin fehlerfrei (alte Version),
  neues Assessment nutzt neue Enum.
- **Snapshot/Render-Smoke:** alle Templates rendern weiter (PDF/DOCX) nach `qb_display`-Änderung.

### 6.4 Risiken

- **Aggregation bleibt fachlich offen** (1a §4.8 / `[?]`): Wir dürfen **keinen** A–D-Gesamtscore erfinden.
  Risiko, dass Nutzer eine „Note" erwartet → klare UI-Kommunikation „Self-Assessment, kein MD-Ergebnis".
- **Status-Enum-Erweiterung** muss rein additiv sein, sonst brechen Alt-Assessments (CHECK-Constraint).
- **QB-Umnummerierung 1b** betrifft mehrere Stellen (Slots, Generator, Export, Frontend) — Gefahr von
  Inkonsistenzen; zentrale `qb_display`-Funktion verpflichtend nutzen.
- **Bewertungsebene Item vs. Aspekt** (§1.3): falls Bewertung auf Aspekt-Ebene wandert, ist die
  `ReadinessAnswer.item_id`-FK-Semantik betroffen → sauber migrieren oder Items als Self-Check belassen.
- **`_EXPECTED_QBS`/`_QB_TITLE` nicht in `mappe_slots.py`** gefunden — vor Umsetzung Fundort verifizieren,
  sonst wird die 1b-Korrektur an der falschen Datei gemacht.

---

## 7. Offene Entscheidungen für den Nutzer

1. **Aggregation A–D über Aspekte/Stichprobe:** Die Quelle belegt **keinen** Algorithmus (`[?]`, 1a §4.8).
   → Soll das Produkt (a) nur die **Verteilung + Worst-Case** je QB zeigen (empfohlen, quellentreu), oder
   (b) eine eigene, klar als „produktintern, nicht amtlich" gekennzeichnete Heuristik (z. B. „C/D = Handlungsbedarf")?
2. **Bewertungsebene:** Bewertung auf **Aspekt-Ebene** (QPR-konform) — sollen die heutigen `ChecklistItem`s zu
   reinen Self-Check-Hilfen werden, oder bleibt die Antwort am Item (mit aspekt-aggregierter Anzeige)?
3. **Self-Assessment-Tiefe der personenbezogenen QBs:** Sollen QB1–QB3/1a + QB1/1b überhaupt mit A–D
   self-assessbar sein (mit Disclaimer), oder nur als **Nachweis-/Struktur-Checkliste** („habe ich die
   Dokumente/Prozesse?") ohne A–D? (`md_only`-Flag.)
4. **`evidence_state`-Feld:** Umsetzen, um „D nie nur wegen Doku" technisch zu erzwingen — oder nur als
   UI-Hinweis ohne eigenes Feld?
5. **Datenschutz/Einwilligung als eigener Bereich:** Einen produkteigenen „Compliance/Voraussetzungen"-
   Bereich einführen (statt erfundener QB5.6.x-Codes) — ja/nein?
6. **1b-Aspekt 1.4 (Alltagsgestaltung):** In 1a gibt es dazu **keinen** QB1-Aspekt (liegt dort unter QB2.8).
   Soll der gemeinsame Slot-Katalog das prüfteilabhängig zuordnen (1a→QB2.8, 1b→QB1.4)?
7. **Code-Konvention der Aspekt-Codes:** `1a-2.6` vs. `A1a-2.6` vs. `QB2.6@1a` — verbindlich festlegen,
   damit Seed, `mappe_slots`, `doc_requirements` konsistent sind.
8. **Abrechnungsprüfung im Produkt:** Eigener binärer Bereich (ja/nein + Freitext, ≥7 Tage) — als Slot/Aspekt
   aufnehmen oder vorerst auslassen? (Heute nicht modelliert.)
