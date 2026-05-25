# PROJEKT P4 — Intake-Rollout-Framework

> Umsetzungsreife Spezifikation. Mappt auf AP4 (QB1 als Referenz) + AP5 (Rollout QB2–QB5)
> der Master-Synthese (`docs/redesign-plan/10-master-synthese.md`).
> Sprache der Inhalte/Items: Deutsch. Stand: 2026-05-25.

> **WICHTIGE AUSGANGSLAGE (Code verifiziert):** Das Intake-Framework ist **bereits gebaut und
> live** — Schema (Migration 0017), Seed-Loader, API (`/api/intake/*`), Service mit
> Score-Cutover (write-through nach `readiness_answer`), `facts_service` (P1) mit
> Read-Time-Projektion `intake.<fact_key>`, sowie Frontend (`IntakeBlock`, `MassnahmenPlan`,
> Bestandsaufnahme-Seite). **QB1–QB5 für 1a UND 1b sind als YAML inhaltlich vorhanden**
> (siehe Abschnitt 6.3). P4 ist daher **kein Greenfield-Bau, sondern ein
> Härtungs-/Qualitäts-/Vollständigkeits-Projekt:** Referenz-QB (QB1) fachlich abnehmen,
> die fact-Brücke (P1) und den Status-Pfad (P2) konsolidieren, je QB Persona-Runden
> fahren und offene Inhaltslücken/Bugs schließen. Diese Spec dokumentiert sowohl den
> Ist-Stand als auch die noch zu erledigende Restarbeit, klar getrennt.

---

## 1. Mappt auf

| Arbeitspaket (Master-Synthese §6) | Inhalt | P4-Abdeckung |
|---|---|---|
| **AP4 — QB1 als Referenz** | intake-YAML + `IntakeBlock`-Rendering + Maßnahmenplan-Ansicht; mit Test-Personas validieren | Referenz-Rollout + fachliche Endabnahme QB1 (1a+1b) |
| **AP5 — Rollout QB2–QB5** | intake-YAML je QB | Ausweitung, je QB Persona-Runde + fachlicher Check |

Berührt zusätzlich (als **Konsument**, nicht als Owner):
- **P1 (facts):** `org_facts`, `IntakeQuestion.fact_key`, `facts_service.build_facts/set_fact`.
- **P2 (engine):** `readiness_engine.aggregate_signals/item_from_options/derive/signal_to_legacy_status`.

P4 **besitzt** das intake-YAML-Format + die Inhalte (Items/Fragen/Optionen/Signale/Aktionen),
den Seed-Loader, das `IntakeBlock`/`MassnahmenPlan`-Rendering und das Rollout-Vorgehen je QB.
P4 **besitzt nicht** das Engine-Aggregat (P2) oder das Fakten-Datenmodell (P1) — diese werden
abgestimmt verwendet (siehe Abschnitt 3).

---

## 2. Ziel & Nutzen

**Ziel:** Den Readiness-Check vom Selbst-Audit (A/B/C/D-Selbstbenotung) auf die **objektive,
geführte Bestandsaufnahme** umstellen — flächendeckend über alle Qualitätsbereiche (QB1–QB5)
beider Prüfteile (1a ambulant, 1b stationär/teilstationär). Der Nutzer beschreibt seinen
**Ist-Stand** in fragenspezifischen, neutralen Optionen; das **System** leitet daraus das
Bereitschaftssignal (`stark`/`teil`/`offen`/`nz`) und den Maßnahmenplan ab.

**Nutzen (HEART):**
- **Happiness:** Keine „Versager"-Note. Lücken werden als Chance + konkrete Hilfe (Vorlage,
  Prozess-Hinweis, Nachweis) gerahmt. „Fachhandeln ≥ Doku-Vollständigkeit" (mündlich reagiert,
  aber nicht dokumentiert → `teil`, **nicht** `offen`) bildet die QPR-2026-Realität ab.
- **Engagement/Retention:** Progressive Disclosure, QB-Navigation mit Fortschrittsring, dezente
  Gamification, Ein-Klick-Aktionen → der Check wird vom Pflichttermin zum laufenden Werkzeug.
- **Task success:** Ehrlichere Daten (objektive Fragen statt Selbstnote) füllen den
  Daten-Graphen R1 (Fakt→Frage→Dokument→Nachweis→Status), der die Vitrine „Mappe" und die
  Fall-/Plausibilitäts-Intelligenz R2 speist — der eigentliche Moat (`_konzept.md`).

**Mehrwert-Hypothese:** Objektive Fragen liefern belastbarere Daten als Selbstnoten; aus
denselben Antworten entstehen ohne Doppeleingabe Score, Dashboard, Report, Maßnahmenplan und
Mappe. „Realität einmal erfassen → das System baut & pflegt die prüfungsfertige QM-Welt."

---

## 3. Abhängigkeiten (P1 facts, P2 engine)

### 3.1 P2 — Engine (`app/services/readiness_engine.py`)
P4 ruft die reinen Engine-Funktionen, definiert sie aber **nicht**:
- `aggregate_signals(list[str]) -> str` — strengstes Signal gewinnt (`offen`>`teil`>`stark`),
  `nz` neutral. Genutzt in `save_response` (pro Frage) und `build_plan` (pro Item).
- `item_from_options(signals, scorable) -> ItemReadiness` — `scorable=False` (QB4 freitext) → `nz`.
- `derive(items) -> ReadinessResult` — QB-Ampeln + Stärken + priorisierte Maßnahmen
  (severe→offen→teil).
- `signal_to_legacy_status(signal, bewertungstyp)` — Brücke für den Score-Cutover (write-through).

**Vertrag mit P2:** Die Signal-Skala, die Aggregationsregel und die Legacy-Abbildung sind
Engine-Eigentum. P4 produziert nur valide Signal-Werte in den YAMLs (`stark|teil|offen|nz`).
Ändert P2 das Aggregat/die Severe-Logik, muss P4 keine YAMLs anpassen.

### 3.2 P1 — Facts (`app/services/facts_service.py`, `org_facts`, `IntakeQuestion.fact_key`)
**Verifizierter Ist-Stand — wichtig:** Die intake-Antwort wird **read-time projiziert**, nicht
write-time gespiegelt. `facts_service.build_facts()` liest beim Assemblieren über
`_project_intake()` alle `intake_responses` des aktiven/jüngsten Assessments, joint auf
`intake_questions.fact_key` und legt `intake.<fact_key>` ins `Facts`-Objekt (Wert =
`{selected_option_ids, scale_value?, freetext?, signal?}`). `save_response` schreibt **derzeit
nichts** nach `org_facts`.

Daraus folgt der **Vertrag mit P1**, der mit p2-engine abzustimmen ist (offene Frage A–C in der
SendMessage):

> **Empfehlung P4 (zur Abstimmung):** Beim Intake bleibt die **Read-Time-Projektion** die
> Quelle der `intake.*`-Fakten — `intake_responses` ist die Wahrheit, `facts_service` projiziert
> sie. `org_facts` (via `set_fact`) wird vom Intake **nur** für *explizite Nutzer-Overrides* bzw.
> *inferierte* Werte genutzt, nicht als Spiegel jeder Antwort (sonst doppelte Wahrheit). Damit
> ist `IntakeQuestion.fact_key` korrekt der Projektions-Schlüssel und es ist **keine zusätzliche
> Schreib-Logik in `save_response` nötig**. Falls P2 für die Regel-Registry materialisierte
> `org_facts` braucht (Performance/Indizierung), kann ein optionaler write-through mit
> `source="intake", confidence="abgeleitet"` ergänzt werden — `abgeleitet` füllt nur Lücken und
> überschreibt explizite Overrides nicht.

**Abhängigkeit für Rollout:** `fact_key` muss je intake-migriertem Item bewusst vergeben werden,
damit P2-Regeln darauf zeigen können. P4 stellt sicher, dass jede Frage mit Vernetzungsrelevanz
einen stabilen, präfixfreien `fact_key` trägt (siehe 6.4) — die Engine/Regel-Registry (P2) hängt
ihre Inferenz daran.

### 3.3 Katalog (Voraussetzung)
Der Seed bindet intake-YAML über `item_code` an die **aktive Katalogversion** des Prüfteils
(`get_active_version` + Item-Lookup). Daher muss `seed_checklists` **zuerst** laufen
(`docker-entrypoint.sh` Zeile 22–28: erst checklists, dann intake, nicht-fatal). Ändert sich die
amtliche Item-Struktur (neue Katalogversion), müssen die YAML-`item_code`s nachgezogen werden.

---

## 4. Datenmodell & Migrationen

**Vorhanden — keine neue Migration für den Kernpfad nötig.** Migration `0017_intake_schema.py`
legt an: `intake_questions`, `intake_options`, `intake_option_actions`, `intake_responses`,
`org_facts`. Modelle in `app/models/intake.py` (siehe dort die CheckConstraints/Uniques).

Relevante Constraints, die das YAML-Format binden:
- `intake_questions.question_key` **VARCHAR(32)**, UNIQUE `(item_id, question_key)`.
- `intake_questions.input_kind` ∈ `single|multi|scale|freetext_struct`.
- `intake_questions.fact_key` **VARCHAR(64)**, nullable.
- `intake_options.option_key` **VARCHAR(40)**, UNIQUE `(question_id, option_key)`.
- `intake_options.signal` ∈ `stark|teil|offen|nz`.
- `intake_option_actions.action_kind` ∈ `dokument|prozess|nachweis`, `target` **VARCHAR(120)**.
- `org_facts.source` ∈ `intake|stammdaten|staff|event|doc|manuell|inferiert`;
  `confidence` ∈ `explizit|abgeleitet`; UNIQUE `(org_id, fact_key)`.

**Eventuelle Migrationen im Rahmen von P4 (nur falls Inhalte es erfordern):**
- `scale`-Items (input_kind `scale`) brauchen ggf. min/max/step-Metadaten. Derzeit trägt
  `intake_responses.scale_value` einen Integer ohne Skalen-Definition. **Out-of-scope sofern keine
  scale-Frage geseedet wird** (aktuell wird keine genutzt — siehe 13). Falls eine echte Skala
  nötig wird: additive Spalten `scale_min/scale_max/scale_unit` auf `intake_questions` + Migration.
- Keine destruktiven Änderungen. Alles additiv, rückwärtskompatibel (Legacy-Items ohne
  `intake_questions` rendern weiter klassisch).

---

## 5. API / Endpunkte

**Vorhanden in `app/api/intake.py` (prefix `/api/intake`), org-scoped, fremde IDs → 404:**

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/assessments/{ref}/catalog` | Katalog: QB → Items (nur intake-migrierte) → Fragen → Optionen + Aktionen + bisherige Antworten der Org. `ref` = `public_token` ODER numerische id. |
| PUT | `/assessments/{ref}/responses/{question_id}` | Antwort-Upsert. Validiert: Frage in Assessment-Version, Optionen gehören zur Frage, `single` ⇒ ≤1 Option. Speichert + cached `derived_signal` + write-through. 422 bei abgeschlossenem Assessment. |
| GET | `/assessments/{ref}/plan` | Abgeleiteter Plan: `qb_ampeln`, `overall_ampel`, Stärken, priorisierte Maßnahmen mit Aktionen. |
| GET | `/assessments/{ref}/plan.pdf` | Maßnahmenplan als PDF (`intake_pdf.build_plan_pdf`). |

**P4-Restarbeit an der API:** Keine neuen Endpunkte erforderlich. Optional (falls Persona-Tests
es zeigen): Batch-Upsert für mehrere Antworten in einem Request (Performance bei vielen Items in
QB2 mit 35 Items/47 Fragen) — derzeit pro Frage ein PUT, vom Frontend entprellt. **Defer**, bis
ein Performance-Problem belegt ist.

---

## 6. Services / Kernlogik

### 6.1 intake-YAML-Format (Owner: P4)
Eine Datei je `(QB, Prüfteil)` in `apps/backend/seed/intake/<qbN>_<teil>.yaml`. Der Loader
(`seed_intake.py`) globt **alle** `seed/intake/*.yaml` — eine neue Datei wird automatisch
mitgeseedet (kein Code-Edit). Struktur:

```yaml
pruefteil: "1a"                 # "1a" | "1b" — bindet an die aktive Katalogversion des Teils
items:
  - item_code: "QB1.2.1"        # MUSS in der aktiven Katalogversion existieren, sonst Skip+Warn
    questions:
      - question_key: "sturz_umgang"     # ≤32 Zeichen, UNIQUE je item
        prompt: "Wie gehen Sie mit einem erkennbaren Sturzrisiko um?"
        help_text: "Amtl. QB1 prüft offenkundige Risiken OHNE Pflicht-Skala …"   # Tooltip
        input_kind: "single"             # single | multi | scale | freetext_struct
        fact_key: "qb1_sturz_umgang"     # ≤64 Zeichen; Projektions-Schlüssel für P1 (intake.*)
        required: false
        options:
          - option_key: "erkannt_geplant_beraten"          # ≤40 Zeichen, UNIQUE je Frage
            label: "Wir erkennen es, planen Maßnahmen und beraten die Person/Angehörige"
            signal: "stark"                                  # stark|teil|offen|nz — System wertet
            helptext: "Optionaler kontextueller Hinweis unter der Auswahl"
            actions:
              - kind: "nachweis"                             # kind ODER action_kind (beide ok)
                target: "Beratungs-/Maßnahmenvermerk Sturz"
          - option_key: "muendlich_reagiert"
            label: "Wir reagieren, dokumentieren es aber nur knapp"
            signal: "teil"     # WICHTIG: Fachhandeln ohne Doku = teil, NICHT offen (QPR-2026)
            actions:
              - kind: "dokument"
                target: "sturzprotokoll"     # MUSS in document_generator.REGISTRY existieren
          - option_key: "kein_vorgehen"
            label: "Dafür gibt es noch kein festes Vorgehen"
            signal: "offen"
            actions:
              - kind: "dokument"
                target: "sturzprotokoll"
              - kind: "prozess"
                target: "Sturzrisiko fest in die Maßnahmenplanung aufnehmen"
          - option_key: "nicht_angeboten"
            label: "Trifft bei uns nicht zu"
            signal: "nz"
            is_default_nz: true     # Tor-Option: blendet Folgefragen des Items aus (Frontend)
```

**Format-Regeln (Design-Regeln aus `00-uebersicht.md` §14, fachlich verbindlich):**
1. Objektiv/faktenbasiert — gefragt wird *was getan wird*, nie eine Selbst-Note.
2. Keine „Versager"-Option — jede Option ist eine neutrale Tatsache; die Lücke berechnet das System.
3. Fragenspezifische Optionen — auf die konkrete Frage zugeschnitten, kein generisches A/B/C/D.
4. Jede gewertete Option trägt `signal` + i.d.R. ≥1 `action`. `offen`/`teil`-Optionen sollten
   **immer** eine Folge-Aktion tragen (sonst entsteht eine Lücke ohne Hilfe).
5. `dokument:`-Targets werden gegen `document_generator.REGISTRY` validiert; unbekannte werden
   beim Seed übersprungen (oder `strict=True` → ValueError). Vor Rollout je QB die Targets gegen
   `item_template_map.py` + REGISTRY gegenprüfen (fehlende Vorlagen sind eigenes Backlog, NICHT P4).
6. Erste Frage darf eine **Tor-Frage** mit `is_default_nz`-Option sein → Folgefragen entfallen.

### 6.2 Seed-Loader (Owner: P4, vorhanden)
`seed_intake.seed_intake(db, paths=None, strict=False)` — idempotent („create if absent"),
respektiert die Uniques, dedupliziert Aktionen über `(option_id, action_kind, target)`. Toleriert
`kind:` und `action_kind:` im YAML. Kürzt überlange Keys/Targets mit Warnung (Postgres-Schutz).
Skippt Items, deren `item_code` nicht in der aktiven Katalogversion liegt (nicht-fatal). Läuft beim
Container-Start (`docker-entrypoint.sh`), nicht-fatal.

**P4-Empfehlung:** Den Seed in CI mit `strict=True` gegen eine frisch geseedete Katalog-DB laufen
lassen (siehe 10) — fängt unbekannte `item_code`s, ungültige Signale und tote `dokument:`-Targets
**vor** dem Deploy, während der Prod-Start tolerant bleibt.

### 6.3 Mapping intake-Antwort → fact → Status (Kern, abgestimmt mit P2)
Pfad einer Antwort (verifiziert):
1. Frontend `PUT …/responses/{question_id}` mit `selected_option_ids` (+ optional `freetext`).
2. `intake_service.save_response`: ermittelt die Signale der gewählten Optionen
   (`_signals_for_options`), aggregiert via `eng.aggregate_signals` → `derived_signal`, upsertet
   `IntakeResponse` (UNIQUE `(assessment_id, question_id)`), schreibt einen Audit-Log.
3. **Write-through (Score-Cutover, 2026-05-24):** `writethrough_item_score` aggregiert die Signale
   **aller** gewählten Optionen **aller** Fragen des Items, `eng.item_from_options(scorable)`
   + `eng.signal_to_legacy_status(signal, bewertungstyp)` → upsert in `readiness_answer`
   (note/negative_folgen bleiben erhalten). So spiegeln Score/Dashboard/Report/Gaps die
   Bestandsaufnahme als maßgebliche Quelle. Leeres Item (keine Auswahl) → kein Schreiben.
4. **Fact-Brücke (P1, read-time):** `facts_service.build_facts` projiziert die Antwort als
   `intake.<fact_key>` (Wert = `{selected_option_ids, scale_value?, freetext?, signal?}`). Keine
   Schreib-Logik nötig (siehe 3.2).
5. **Plan:** `build_plan` aggregiert je Item, hängt die Aktionen der `offen`/`teil`-Optionen an,
   ruft `eng.derive` → `IntakePlanResponse`.

**Abgestimmt mit p2-engine (2026-05-25) — verbindliche Schnittstelle zur Engine:**
- **Rohe Signale, keine Vor-Aggregation:** P4 reicht der Engine die **rohen Option-Signale** je
  Frage durch; die Aggregation (single/scale = gewählte Option, multi = strengstes,
  freetext_struct = `teil` falls Text sonst `offen`) liegt in `derive()` (P2, `01-architektur` §4.3).
  *Cutover-Folge:* Sobald P2 die Aggregation übernimmt, reduziert sich `save_response` auf
  „`derived_signal` cachen + durchreichen" — die heutige Aggregation in `intake_service` darf dann
  nicht doppelt laufen. (P2 vermerkt den Cutover in `01-architektur` §4.3.)
- **Übergabeformat (P4 liefert, kein ORM):** ein von P4 besessener Helper
  `intake_service.build_intake_by_item(db, org_id, assessment) -> dict[item_id, list[QuestionAnswer]]`
  mit
  ```
  QuestionAnswer = {
    question_key: str,
    input_kind: "single"|"multi"|"scale"|"freetext_struct",
    option_signals: list[str],            # rohe Signale der gewählten Optionen
    freetext_present: bool,
    scale_value: int | None,              # für input_kind=scale
    chosen_option_actions: list[(kind, target)],   # ALLE gewählten Aktionen; P2 filtert nach Signal
  }
  ```
  `derive()`/`build_action_plan` (P2) filtert die Aktionen selbst nach Signal (heute hängt
  `build_plan` nur `offen`/`teil`-Aktionen an — diese Filterung wandert in die Engine).

**Offen — Antwort von p2-engine ausstehend (steuert, ob 6.3-Schritt 4 Schreib-Logik braucht):**
- **Materialisierung der `intake.*`-Fakten:** P4 hat klargestellt, dass es **kein
  `facts_from_intake`/write-through** gibt — `build_facts._project_intake` liest die
  `intake_responses` **read-time** über `intake_questions.fact_key`. Damit ist `org_facts` beim
  Upsert nicht nötig, um aktuell zu sein. **Default (P4-Empfehlung): keine Schreib-Logik** —
  Schritt 4 in 6.3 bleibt reine Projektion. **Falls** die Regel-Registry materialisierte
  `org_facts` braucht (Index/Performance/Frage↔Frage-Inferenz), ergänzt P4 in `save_response` ein
  optionales `set_fact(source="intake", confidence="abgeleitet")` (abgeleitet ⇒ explizite
  Nutzer-Overrides gewinnen). Sobald p2-engine bestätigt, wird die gewählte Variante hier verbindlich.
- **Verbleib des Legacy-write-through** (`writethrough_item_score` → `readiness_answer`): bleibt,
  bis P2 den Status direkt aus Fakten/Signalen ableitet — dann kann er entfallen (P2-Entscheidung).

### 6.4 Rollout-Vorgehen je QB (das eigentliche P4-Werk)
Für jeden `(QB, Prüfteil)` derselbe wiederholbare Ablauf:

1. **Quellen lesen:** `docs/redesign-plan/qbN.md` (fachlicher Detailplan: objektive Frage +
   Optionen + Signal + Aktion + Vernetzung je Item) + `20-experten-review.md` (GO/Caveats).
2. **Auf aktive Item-Struktur mappen:** Die qbN.md-Pläne sind teils auf eine ältere Seed-Gliederung
   geschrieben; die `item_code`s müssen **treu** auf die aktive Katalogversion abgebildet werden
   (so bereits in `qb1_1a.yaml` dokumentiert: 17-Item-Plan → 9 amtliche Items). 1b-Struktur ist
   QB1/QB2/QB3 (QB3 = QM & Hygiene, binär) — **nicht** QB1/2/4/5 (`10-master-synthese.md` §9).
3. **YAML schreiben/prüfen:** Format 6.1; Signale, Aktionen, `fact_key`, Tor-Fragen setzen.
4. **`dokument:`-Targets validieren:** gegen `document_generator.REGISTRY` + `item_template_map.py`.
   Fehlende Vorlagen → Backlog-Notiz (eigenes Projekt), Option behält `prozess:`/`nachweis:`.
5. **Seed strict in CI** (frische Katalog-DB) — grün = strukturell korrekt.
6. **Persona-Runde** (Abschnitt 10) — fachliche/UX-Validierung; Findings zurück in die YAML.
7. **Experten-Endabnahme** der fachlich heiklen Items (QB1-Skalen, QB4-Neutralität, QB3-AKI,
   QB5-Fristen) durch einen Menschen (`20-experten-review.md` listet die Flags je QB).

**Ist-Stand je Datei (verifiziert, `grep`):**

| Datei | Items | Fragen | Status |
|---|---|---|---|
| `qb1_1a.yaml` | 9 | 13 | Referenz; **help_text-Skalen-Fix vor Rollout** (s. 12) |
| `qb1_1b.yaml` | 10 | 12 | vorhanden; Persona+Experten ausstehend |
| `qb2_1a.yaml` | 35 | 47 | vorhanden; größter Umfang → Persona-Aufwand hoch |
| `qb2_1b.yaml` | 6 | 13 | vorhanden |
| `qb3_1a.yaml` | 19 | 19 | vorhanden; **AKI-Intervall-Fix** (s. 12) |
| `qb3_1b.yaml` | 13 | 15 | vorhanden (1b-QB3 = QM/Hygiene, binär) |
| `qb4_1a.yaml` | 6 | 13 | vorhanden; **scorable=False** (freitext, nie Lücke) |
| `qb5_1a.yaml` | 9 | 11 | vorhanden; binär; **§71-8-J-Rahmenfrist-Check** (s. 12) |
| `qb5_3_1a.yaml` | 6 | 9 | vorhanden (QM/Hygiene-Teil) |

→ Inhaltlich ist der Rollout **breit angelegt**; die Restarbeit ist primär **fachliche Abnahme +
Persona-Validierung + Bugfixes**, nicht Neuschreiben.

---

## 7. Frontend / UI

### 7.1 IntakeBlock-Rendering (`apps/web/components/readiness/IntakeBlock.tsx`, vorhanden)
Rendert EIN intake-Item: klappbarer Kopf (Kurztitel via `shortTitle`, Item-Code, abgeleiteter
Signal-Chip „aus Ihren Angaben abgeleitet – keine Note"), Fragen mit fragenspezifischen Optionen
(Radio bei `single`, Checkbox bei `multi`), Freitext bei `freetext_struct` bzw. optionaler
„Eigener Weg / Beleg"-Eingabe. Eigenschaften:
- **Item-Signal** = client-seitig dasselbe Aggregat wie Backend (`aggregateSignals` in `lib/intake.ts`).
- **Progressive Disclosure:** Tor-Option mit `is_default_nz` → Folgefragen werden ausgeblendet
  („N weitere Fragen entfallen").
- **Lücken-CTA:** bei `offen`/`teil` werden `prozess:`/`nachweis:`-Hinweise gelistet und
  `dokument:`-Aktionen via `GapTemplateActions` (Ein-Klick „Vorlage erstellen") angeboten.
- **„Fertig & gut" startet eingeklappt**, Lücken bleiben offen; amtlicher Prüftext nur auf Wunsch.

**P4-Restarbeit (rendering):** Nur falls Persona-Tests neue Bedarfe zeigen. Der `scale`-Input-Kind
ist im Typ vorgesehen, aber **nicht gerendert** (kein Slider) — solange keine scale-Frage geseedet
wird, kein Handlungsbedarf. Bei Bedarf: Slider-Variante im `IntakeQuestionRow` ergänzen.

### 7.2 Maßnahmenplan-Ansicht (`MassnahmenPlan.tsx` + `bestandsaufnahme/page.tsx`, vorhanden)
Die Bestandsaufnahme-Seite (`/readiness/[id]/bestandsaufnahme`) zeigt: Kopf mit Status + PDF-/
Abschließen-Aktionen, **sticky QB-Navigation** mit Fortschrittsring + Gamification-Text, **einen
aktiven QB** (weniger Scrollen) mit `IntakeBlock`-Liste, und als sticky Aside den `MassnahmenPlan`:
Gesamt-Ampel, QB-Ampeln, „Das läuft schon gut" (Stärken), priorisierte „Nächste Schritte" mit
Prio-Badge (Dringend/Offen/Im Aufbau) + Sprung zum Item + Aktions-Liste. Optimistisches Speichern
mit Rollback, entprellter Plan-Refresh, Deep-Link `#qb-QBn`.

**P4-Restarbeit (UI):** Keine strukturelle. Per QB im Persona-Test prüfen: Labeltexte verständlich
(Leichte Sprache), Optionen nicht abgeschnitten, Chips korrekt, QB-Labels über `qb-labels.ts` je
Prüfteil korrekt (1b war historisch falsch, lt. `10-master-synthese.md` §9 korrigiert — **regress-
test**).

---

## 8. Wiederverwendung

P4 baut fast vollständig auf Vorhandenem auf:
- **Schema/Modelle/Migration:** `app/models/intake.py`, `migrations/0017_intake_schema.py`.
- **Seed:** `seed/seed_intake.py` (Glob-Loader, idempotent, REGISTRY-Validierung).
- **API/Repo/Service:** `app/api/intake.py`, `app/repositories/intake_repository.py`,
  `app/services/intake_service.py`, `app/services/intake_pdf.py`.
- **Engine (P2):** `readiness_engine` — Signal-Aggregation/Ableitung wiederverwendet, nicht dupliziert.
- **Facts (P1):** `facts_service` — Read-Time-Projektion `intake.*` wiederverwendet.
- **Vorlagen-Verknüpfung:** `document_generator.REGISTRY`, `item_template_map.py` (Targets/CTAs).
- **Frontend:** `IntakeBlock`, `MassnahmenPlan`, `GapTemplateActions`, `lib/intake.ts`,
  `lib/qb-labels.ts`, `bestandsaufnahme/page.tsx`.
- **Inhalts-Quelle:** `docs/redesign-plan/qb1.md…qb5.md` + `20-experten-review.md`.

Neu zu erstellen: praktisch nur **Inhalte/Korrekturen in den YAMLs** + ein CI-Strict-Seed-Check.

---

## 9. Akzeptanzkriterien

**Pro QB (× Prüfteil):**
1. `seed_intake(strict=True)` gegen eine frisch geseedete aktive Katalog-DB läuft fehlerfrei:
   kein unbekannter `item_code`, kein ungültiges `signal`/`input_kind`/`action_kind`, kein totes
   `dokument:`-Target (`skipped_items==0`, `skipped_actions==0` für diese QB-Datei).
2. Jedes intake-migrierte Item erscheint im `/catalog` und rendert fehlerfrei im `IntakeBlock`.
3. Jede `offen`-/`teil`-Option trägt ≥1 Folge-Aktion (keine Lücke ohne Hilfe).
4. Keine Option fragt eine Selbst-Note ab; keine „Versager"-Option (Design-Review je QB).
5. „Mündlich reagiert, nicht dokumentiert" → `teil`, nie `offen` (QPR-2026, je betroffenem Item).
6. Antwort → `derived_signal` korrekt; write-through setzt `readiness_answer`-Status erwartungsgemäß
   (typ-bewusst: ABCD/binär/freitext); `build_plan` priorisiert severe→offen→teil.
7. `facts_service.build_facts` projiziert die Antworten der QB-Fragen mit gesetztem `fact_key` als
   `intake.<fact_key>` (Integrationstest).
8. QB4-Items (`bewertungstyp=freitext`, `scorable=False`) erzeugen **nie** eine Lücke/Maßnahme.
9. QB-Labels/Icons im Frontend für 1a UND 1b korrekt (`qb-labels.ts`).
10. Persona-Runde je QB ohne fachlichen Showstopper; Findings adressiert (10).

**Projektweit:** Alle vorhandenen `tests/test_intake_*` + `test_facts_service` + `test_readiness_*`
grün; Bestandsaufnahme-Seite manuell für je ein 1a- und 1b-Org durchlaufen.

---

## 10. Teststrategie (Persona-Runden je QB)

1. **Strukturtests (automatisiert, vorhanden + erweitern):** `tests/test_seed_intake.py`,
   `tests/test_intake_api.py`, `tests/test_intake_content_qbN*.py` (pro QB ein Content-Test, der
   Item-Codes, Signale, Aktionen, Tor-Optionen prüft). **P4 ergänzt** je neu validiertem QB einen
   Content-Test + erweitert `test_facts_service` um die `intake.<fact_key>`-Projektion.
2. **Strict-Seed in CI:** Job, der Katalog + intake gegen eine Wegwerf-DB mit `strict=True` seedet.
3. **Persona-Runde je QB** (AP4/AP5-Kern): mit den Test-Personas aus `docs/persona-tests/`
   (Wissensbasis) die Bestandsaufnahme für die QB-Items durchspielen. Prüfkriterien:
   - Verständlichkeit der `prompt`/`label` (Leichte Sprache, kein Fachjargon ohne Tooltip).
   - Findet die Persona ihre Realität in einer Option wieder (keine „passt nicht"-Fälle)?
   - Ist das abgeleitete Signal fachlich plausibel (insb. „Fachhandeln ≥ Doku")?
   - Sind die Folge-Aktionen konkret und hilfreich (richtige Vorlage/Prozess/Nachweis)?
   - Maßnahmenplan: richtige Priorisierung, sinnvolle Stärken, korrekte QB-Ampel.
   Reihenfolge: **QB1 (Referenz) zuerst** → Muster festzurren → QB2–QB5.
4. **Fachliche Endabnahme (Mensch):** je QB die Flags aus `20-experten-review.md` gegen
   Primärquellen prüfen, bevor Inhalte „scharf" gehen.

---

## 11. Aufwand (je QB)

Annahme: Infrastruktur steht, Inhalte als YAML vorhanden → Restaufwand = Härtung/Abnahme.

| QB / Teil | Restaufwand | Treiber |
|---|---|---|
| **AP4 — QB1 1a (Referenz)** | **M** | help_text-Skalen-Fix, Persona-Muster festlegen, Content-Test, Experten-GO einarbeiten |
| QB1 1b | S–M | Persona + Experten |
| QB2 1a | **L** | 35 Items / 47 Fragen — größter Persona-/Review-Umfang; Grundpflege↔Behandlungspflege-Abgrenzung |
| QB2 1b | S | 6 Items |
| QB3 1a | M | 19 Items + **AKI-Intervall-Fix** + Leistungs-Gating (AKI/pHKP-Filter) |
| QB3 1b | M | QM/Hygiene binär; Mapping-Korrektheit 1b |
| QB4 1a | S | 6 Items, beschreibend (scorable=False) — primär Neutralitäts-/Schutz-Strang prüfen |
| QB5 1a (+ qb5_3) | M | binär; §71-8-J-Rahmenfrist-Check, Hygiene-Intervall |
| Querschnitt | M | CI-Strict-Seed, facts-Projektionstest, qb-labels-Regress, P1/P2-Abstimmung einpflegen |

Grobschätzung Gesamt-Restarbeit: **~3–5 Personen-Wochen**, dominiert von QB2/1a + den vier
Experten-Endabnahmen. (Ohne die Abnahmen wäre der reine Tech-Anteil deutlich kleiner.)

---

## 12. Risiken

1. **Fachliche Fehlinhalte gehen live, weil Infrastruktur „fertig" aussieht.** Die YAMLs sind
   geseedet und im Live-Pfad, aber **noch nicht vollständig fachlich abgenommen**. *Mitigation:*
   Endabnahme je QB als Gate vor „scharf"; bis dahin Bestandsaufnahme je Prüfteil bewusst nur für
   abgenommene QBs freischalten (Frontend zeigt sonst „klassische Checkliste").
2. **QB1-help_text verlangt noch Pflicht-Skalen** (STRATIFY/Morse/Braden/MNA/MUST/NRS/BESD), was
   `20-experten-review.md` Punkt 1 als sachlich falsch für den ambulanten QB1 markiert. *Mitigation:*
   help_text/evidence_hint vor Rollout entschärfen (Skalen nur als optionaler Stärke-Beleg).
3. **AKI-Potenzialerhebungs-Intervall** (qb3): 6-Monats-Regelintervall, jährlich nur bei
   Negativbefund, Verzicht erst nach 2× negativ über ≥2 J. — qb3.md/Seed-Texte korrigieren.
4. **§71-Check misst Betriebszugehörigkeit statt 8-J-Rahmenfrist** (qb5) — fachlich falsch.
5. **1b-Strukturverwechslung** (QB1/2/3 aktiv vs. inaktive QB1/2/4/5-Datei) hat schon Live-Bugs
   verursacht (qb-labels, Mapping). *Mitigation:* Regress-Test + Mapping gegen aktive 1b-Version.
6. **Tote `dokument:`-Targets** werden im Prod-Seed still übersprungen → Option ohne Vorlage.
   *Mitigation:* CI-Strict-Seed deckt das vor Deploy auf.
7. **Doppelte Wahrheit bei Fakten**, falls `save_response` zusätzlich `set_fact` spiegelt, während
   `facts_service` schon read-time projiziert. *Mitigation:* P1/P2-Abstimmung (3.2) vor jedem
   Schreib-Pfad festziehen; Default = nur Projektion.
8. **Score-Cutover-Nebenwirkung:** write-through überschreibt `readiness_answer`-Status auch dort,
   wo zuvor manuell anders bewertet wurde. *Mitigation:* note/negative_folgen bleiben erhalten
   (verifiziert); Verhalten in Persona-Runde explizit prüfen.
9. **QB2/1a-Umfang** (35 Items) → Persona-Ermüdung/Review-Lücken. *Mitigation:* Tor-Fragen +
   Leistungs-Gating konsequent nutzen, um nicht relevante Items auszublenden.

---

## 13. Out-of-scope

- **Engine-Interna (P2):** Signal-Aggregation, `derive`, Severe-Logik, Status-Ableitung — gehören
  P2. P4 nutzt sie nur.
- **Fakten-Datenmodell/Projektionsregeln (P1):** `org_facts`, `build_facts`-Konfliktregeln — P1.
- **Vernetzung „scharf" (AP6):** Leistungs-Relevanz 3-stufig, Mitarbeiter→Qualifikation,
  Leitlinien, Ereignis→„belegt", Frage↔Frage-Inferenz über `fact_key` — eigenes Projekt.
- **Output-Redesign / neue Mappe (AP7):** P4 liefert Maßnahmenplan-Ansicht + PDF, aber nicht die
  interaktive Web-Mappe / den Prüfer-Index.
- **Neue Dokument-Vorlagen:** Fehlende `dokument:`-Targets sind Backlog des Generator-/Template-
  Projekts; P4 notiert sie nur.
- **`scale`-Input-Kind als echte Skala** (Slider + Skalen-Metadaten/Migration): nur falls eine
  scale-Frage tatsächlich gebraucht wird; aktuell keine geseedet.
- **Batch-Upsert-Endpunkt:** defer bis ein belegtes Performance-Problem vorliegt.
- **Multi-Org / Import / KI:** spätere Forschungsrichtungen (`_konzept.md`).
```
