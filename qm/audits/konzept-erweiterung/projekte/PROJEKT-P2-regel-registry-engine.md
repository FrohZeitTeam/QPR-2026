# PROJEKT P2 — Regel-Registry & `readiness_engine.derive()`

> Umsetzungsreife Programmierprojekt-Spezifikation.
> Stand 2026-05-25 · Owner: Teammate `p2-engine` (Team qpr-r1r2).
> READ-ONLY-Grundlagen: `docs/redesign-plan/01-architektur.md` (§3 Regelschicht, §4 Engine),
> `docs/redesign-plan/10-master-synthese.md` (Querschnitt-Befund 1 + 3 + 4, AP1–AP3),
> `qm/audits/konzept-erweiterung/_konzept.md` (R1-Engine-Kern als Wette Rang 1).
> Code-Anker: `app/services/readiness_engine.py` (Skelett vorhanden), `readiness_service.py`
> (`compute_scores`/`build_gaps`, abzulösen), `item_template_map.py`, `staff_qualification_check.py`,
> `checklist_repository.py`.

---

## 1. Mappt auf

| Quelle | Bezug |
|---|---|
| `01-architektur.md` **§3** (Verknüpfungs-/Regelschicht) | EDGES + INFERENCE_RULES, `rules_engine.evaluate` |
| `01-architektur.md` **§4** (Ableitungs-Engine) | `readiness_engine.derive()`, `item_signal`, `build_action_plan` |
| `01-architektur.md` **AP3** (Bau-Reihenfolge) | „Regel-/Ableitungs-Engine", 5–7 PT, kritischer Pfad AP1→AP2→**AP3**→AP4 |
| `10-master-synthese.md` **AP1–AP3** (Roadmap §6) | Engine/Schema; **Katalog-Code-Reconciliation** (Querschnitt-Befund 1) |
| `10-master-synthese.md` **Querschnitt-Befund 1** | Taxonomie-/Mapping-Diskrepanz YAML ↔ Code-Maps → zentrales Reconciliation-AP |
| `10-master-synthese.md` **Querschnitt-Befund 3/4** | freitext nie als Lücke; getrennte Signal-Stränge; D als K.O. |
| `_konzept.md` **Priorisierung Rang 1** | „R1 Daten-Engine-Kern (`facts_service`, Regel-Registry, `derive()`)" |

**Abgrenzung zu Nachbarprojekten:** P1 (`facts_service`/`Facts`) liefert die *Lesequelle*;
P4 (Intake-Schema/`PUT …/intake`) liefert die *Antwort-Signale*. P2 verbindet beide zu
Bereitschaft + Maßnahmenplan und besitzt die **Regel-Registry**.

---

## 2. Ziel & Nutzen

**Ziel.** Eine deklarative Regel-Registry plus eine reine Ableitungsfunktion
`readiness_engine.derive(...)`, die aus den `Facts` (P1) und den Intake-/Legacy-Antworten (P4)
**je Prüf-Item objektiv ein Signal** (`stark/teil/offen/nz`), die **QB-Bereitschafts-Ampel** und
einen **handlungsorientierten Maßnahmenplan** ableitet — als Nachfolger von
`readiness_service.compute_scores()` und `build_gaps()`, additiv und rückwärtskompatibel.

**Nutzen.**
1. **Eine Wahrheit, eine Logik.** Migrierte (Intake-) und Legacy-Items (A/B/C/D, binär, freitext)
   werden auf *dieselbe* Signal-Skala normalisiert → Dashboard, Report und Mappe kennen nur EINE
   Welt. Heute existieren zwei Pfade (`compute_scores` vs. `readiness_engine`-Skelett) mit
   divergierenden Ampel-Definitionen.
2. **Objektiv statt Selbstnote.** Das System wertet (aus Tatsachen-Optionen + Regeln), nicht der
   Nutzer; jede abgeleitete Aussage trägt eine **Begründung** (`reason`) → Transparenz fürs
   MD-Prep und Voraussetzung der QPR-2026-Plausibilitätslogik.
3. **Handlung statt Lücke.** `derive()` produziert „Stärken + To-dos mit Ein-Klick-Vorlage" statt
   einer reinen Lückenliste — der `item_template_map`/Generator-Pfad wird wiederverwendet.
4. **Regeln sind Daten.** Die heute hartcodierte `staff_qualification_check`-Logik und der
   AKI/pHKP-Filter (`filter_tree_for_org`) werden in ein generisches, im PR review-bares,
   unit-testbares Registry-Modell überführt.
5. **Katalog-Code-Reconciliation** (Querschnitt-Befund 1): ein zentraler `catalog_codes`-Layer
   beendet die Diskrepanz, dass `item_template_map`/`staff_qualification_check` QB-Sub-Codes
   verwenden, die nicht der aktiven YAML-Taxonomie entsprechen (1b QB3 = QM/Hygiene, **nicht**
   QB4/QB5; AKI/pHKP unter QB3.2/3.3). Ohne sie greift Gating/Auto-Befüllung ins Leere.

---

## 3. Abhängigkeiten

**Eingehend (P2 braucht):**
- **P1 — `facts_service.build_facts` / `Facts`** (kritisch, Schnittstelle **abgestimmt 2026-05-25**).
  `facts_service.py` + Modell `OrgFact` existieren bereits (Migration 0017); P1 erweitert additiv.
  Lesevertrag siehe §6.2 (`Facts.get/has/match/provenance`, flacher fact_key-Namensraum). P2
  programmiert gegen ein `Facts`-Protocol; bis P1 fertig ist, deckt ein Test-Fake (`FakeFacts`) die
  Engine-Tests ab. Materialisierung abgeleiteter Fakten via P1.`apply_derived_facts` (separat).
- **P4 — Intake-Antworten** (kritisch für migrierte Items). Liefert je Item die Option-Signale +
  gewählten `actions`. Format siehe §6.3. Bis dahin testet P2 nur über den Legacy-Pfad +
  synthetische `ItemSignalInput`.
- **AP1-Schema** (`intake_*`, `org_facts`) und Katalog (`checklist_*`) — bestehen bzw. werden in P1/P4
  migriert; P2 fügt **keine** eigene Tabelle hinzu (außer optional read-only Reconciliation-Map, §4).

**Ausgehend (auf P2 baut):**
- Katalog-/Readiness-API (`GET …/{ref}`, neu `GET …/plan`) konsumiert `ReadinessResult`/`ActionPlan`.
- Frontend-Ergebnis-Ansicht (Maßnahmenplan) und Report-PDF (AP7) konsumieren dieselben Strukturen.

**Bestand, der wiederverwendet wird (nicht ersetzt):**
- `app/services/readiness_engine.py` — vorhandenes Signal-/Ampel-Skelett ist die Keimzelle (§8).
- `document_generator.REGISTRY`, `item_template_map`, `mappe_slots` — Vorlagen-/Beleg-Kreis.
- `staff_qualification_check` — wird zur Referenz-`InferenceRule` (Verhalten identisch).

---

## 4. Datenmodell & Migrationen

**Grundsatz: P2 ist primär Code, kein neues Schema.** Regeln sind eine **Code-Registry**
(`01-architektur §3.2`: „Registry-first, Tabelle-optional"). P2 liest bestehende/von P1/P4
migrierte Tabellen, persistiert selbst **nichts Abgeleitetes** (kein Stale-Cache, §3.4 dort).

### 4.1 Keine eigene Pflicht-Migration
`derive()` ist eine reine Funktion. `intake_*`, `org_facts`, `readiness_answer_evidence` kommen aus
P1/P4 (Migrationen 0017–0020). P2 setzt voraus, dass `intake_responses.derived_signal` existiert
(gecachtes Aggregat zur Anzeige; Quelle bleiben die Optionen).

### 4.2 Katalog-Code-Reconciliation (Querschnitt-Befund 1) — eigenes Teil-AP
Die Code-Maps (`item_template_map`, `staff_qualification_check`, `leitlinien_library`) nutzen
Sub-Codes, die nicht 1:1 der aktiven YAML-Taxonomie entsprechen. **Lösung als deklarative Map,
keine Datenmigration:**

```python
# app/services/rules/catalog_codes.py  (neu — Single Source of Truth für Code↔Taxonomie)

# Kanonische Aspekt-/Item-Identität je Prüfteil. Bildet die im Code verstreuten
# Sub-Codes auf die AKTIVE YAML-Taxonomie ab und macht Sonderfälle explizit.
#   - 1b QB3 = "QM & Hygiene" (binär)  [Master-Synthese §9: NICHT QB4/QB5]
#   - 1a AKI = Aspekt QB3.2, pHKP = QB3.3 (Code-Konvention, im YAML als Items unter QB3)
CANONICAL_ASPECTS: dict[str, dict[str, str]] = {
    "1a": {"QB3.2": "aki", "QB3.3": "phkp", ...},
    "1b": {"QB3": "qm_hygiene", ...},
}

def resolve_item(pruefteil: str, item_code: str) -> ItemRef: ...
def is_special_aspect(pruefteil: str, aspect_code: str) -> str | None:  # "aki"|"phkp"|None
    ...
```

Optional (nur falls das Frontend die Map generisch ausliefern muss, §3.2 dort): ein idempotenter
`seed_rules.py` materialisiert die Reconciliation read-only — **im MVP nicht nötig**.

> **In-scope von P2 ist hier die *strukturelle* Reconciliation** (eine Quelle für Code↔Taxonomie,
> auf die EDGES/Regeln/`item_template_map` zugreifen). Die *inhaltlichen* `item_template_map`-Bugs
> (Querschnitt-Befund 2: 1b-QB2→Gewaltschutz, `QB2.5.3`=Hautbefund etc.) gehören in **AP0**
> (Sofort-Fixes) — P2 stellt nur sicher, dass die korrigierte Map gegen die kanonischen Codes
> validiert wird (§10).

---

## 5. API/Endpunkte

P2 liefert die **Service-Ergebnisse**; die Endpunkt-Verdrahtung teilt es sich mit P4 (Antworten)
bzw. dem API-Layer. Alle Felder **additiv** (bestehende Clients brechen nicht).

### 5.1 `GET /api/readiness/assessments/{ref}` — erweitert
Zusätzlich zur heutigen `qb_scores`-Struktur ein neues Feld aus `ReadinessResult`:
```jsonc
"readiness": {
  "qb": { "QB1": { "bereitschaft": "gelb", "verteilung": {"stark":3,"teil":1,"offen":0,"nz":2},
                   "relevante_items": 4, "belegte_items": 2 }, ... },
  "gesamt": { "bereitschaftsgrad": 0.62, "ampel": "gelb" },
  "straenge": { "ergebnis": "gelb", "schutz": "gruen", "qm": "gruen" },   // Befund 4
  "framing": "bereitschaft"
}
```
`overall_score`/`qb_scores` bleiben **bis AP7** befüllt (Alt-UI/Report laufen weiter).

### 5.2 `GET /api/readiness/assessments/{ref}/plan` — neu (Nachfolger `/gaps`)
Liefert `ActionPlan` aus `build_action_plan`:
```jsonc
{ "staerken": [ {"item_code":"QB1.1.1","titel":"…","beleg":{"kind":"dokument","ref":"…"}} ],
  "todos_by_qb": { "QB1": [ {"item_code":"QB1.2.1","titel":"…","warum":"…",
                            "aktion": {"typ":"dokument","template_id":"risikoassessment_bogen"},
                            "prioritaet":1,"severe":false} ] },
  "total_todos": 7 }
```
`/gaps` bleibt als **Alias** erhalten (mappt intern auf `build_action_plan`), bis das Frontend
umgestellt ist.

### 5.3 Begründungs-/Transparenz-Feld
Jede QB-Kachel und jedes To-do trägt optional `reason` (aus den Derivations). Kein eigener
Endpoint — additiv in 5.1/5.2.

> Pydantic-Schemas (additiv) liegen bei den bestehenden Readiness-Schemas; P2 definiert die
> Engine-Dataclasses (§6), der API-Layer mappt sie auf Response-Schemas.

---

## 6. Services/Kernlogik

### 6.0 Modul-Aufteilung
```
app/services/rules/
  catalog_codes.py     # §4.2 — Code↔Taxonomie (Reconciliation)
  edges.py             # deklarative FactEdge-Liste (EDGES)
  inference.py         # InferenceRule-Registry (INFERENCE_RULES) + Referenz-Regeln
  engine.py            # rules_engine.evaluate(facts, catalog) -> RuleResult
app/services/readiness_engine.py   # derive(), build_action_plan(), item_signal() — Skelett erweitern
```

### 6.1 Signal-Skala & Regel-Format (DSL)

Die **Signal-Skala existiert bereits** in `readiness_engine.py`
(`STARK/TEIL/OFFEN/NZ`, `_RANK`, `_SIGNAL_TO_AMPEL`, `aggregate_signals`, `ItemReadiness`,
`qb_ampel`). P2 baut **darauf auf** — kein Re-Design der Skala.

**Deklarative Kanten (`FactEdge`)** — statische `fakt → wirkung`-Beziehungen (01-arch §3.2):

```python
@dataclass(frozen=True)
class FactEdge:
    when_fact: str            # fact_key, z. B. "leistung.aki"
    predicate: str            # "is_true"|"is_false"|"eq"|"gte"|"exists"
    arg: object | None        # Vergleichswert (eq/gte), sonst None
    effect_kind: str          # "hide_aspect"|"set_item_status"|"unlock_question"
                              #   |"answer_question"|"require_document"|"suggest_prozess"
    target: str               # aspect_code | item_code (Glob "QB2.5.*") | question_key | template_id | text
    reason: str               # menschenlesbare Begründung (Pflicht!)
    pruefteil: str | None = None   # None = beide; sonst "1a"/"1b" (Codes kollidieren!)

EDGES: list[FactEdge] = [
    FactEdge("leistung.aki",  "is_false", None, "hide_aspect", "QB3.2",
             reason="Außerklinische Intensivpflege wird nicht angeboten.", pruefteil="1a"),
    FactEdge("leistung.phkp", "is_false", None, "hide_aspect", "QB3.3",
             reason="Psychiatrische häusliche Krankenpflege wird nicht angeboten.", pruefteil="1a"),
    FactEdge("leistung.medikamentengabe", "is_false", None, "set_item_status:nz", "QB2.5.*",
             reason="Keine Medikamentengabe vereinbart → Items nicht zutreffend.", pruefteil="1a"),
]
```

**Inferenzregeln (`InferenceRule`)** — Bedingung→Folgerung über Fakten/Antworten (eval. als reine Fn):

```python
@dataclass(frozen=True)
class Derivation:
    kind: str          # "signal"|"status_nz"|"belegt"|"require_document"|"suggest_prozess"|"answer"
    target: str        # item_code | aspect_code | question_key
    value: object      # signal-string | bool | template_id | text
    reason: str        # Begründung (Transparenz)
    source_rule: str   # rule_id (Audit/Debug)
    materializable: bool = False   # True → P1.apply_derived_facts mappt es auf set_fact(confidence='abgeleitet')

@dataclass(frozen=True)
class InferenceRule:
    rule_id: str
    scope: str                       # "frage_frage"|"leistung_relevanz"|"staff_quali"
                                     #   |"event_nachweis"|"doc_belegt"
    applies_to: tuple[str, ...]      # item_codes/aspect_codes (Glob erlaubt)
    pruefteil: str | None            # None|"1a"|"1b"
    evaluate: Callable[["Facts", "Catalog"], list[Derivation]]

INFERENCE_RULES: list[InferenceRule] = [ STAFF_QUALI_QB5_3_1, EVENT_NACHWEIS_QB1_3, ... ]
```

### 6.2 Lesevertrag gegen `Facts` (P1) — *mit p1-facts abgestimmt (2026-05-25)*
`facts_service.build_facts(db, org_id) -> Facts` ist die **einzige** Lesequelle; die Regeln
iterieren **nicht** selbst über Primärtabellen. P2 programmiert gegen dieses (mockbare) Protocol,
das den realen `Facts`-Vertrag von P1 spiegelt:

```python
class Facts(Protocol):
    values: dict[str, object]                              # flacher fact_key → JSON-Wert
    def get(self, fact_key: str, default: object = None) -> object: ...
    def has(self, fact_key: str) -> bool: ...
    def match(self, glob: str) -> dict[str, object]: ...   # Präfix-/Glob-Abfrage, z. B. "event.QB1.*"
    def provenance(self, fact_key: str) -> "FactProvenance | None": ...  # source/confidence/source_ref_id/reason
```

**fact_key-Namensraum** (stabil, P1-vorgegeben): `org.*`, `leistung.*`, `staff.*`, `intake.<key>`,
`doc.*`, `event.*`, `leitlinie.*`. Werte JSON-serialisierbar (bool/str/num/list/dict).

**Konsequenz für die Regeln** (Korrektur ggü. erstem Entwurf): statt Methoden-Helfer
(`staff_with_function`/`has_document`/`events`) lesen die Regeln flache Keys bzw. `match()`-Aggregate:
- Leistungsflags: `f.get("leistung.aki")` etc. (inkl. Spiegelung der Alt-Flags offers_aki/phkp durch P1).
- Mitarbeiter: `f.get("staff.members") -> list[dict]` (strukturierte Liste; die §71/§53b-**Schwellwerte
  bleiben in der P2-Regel**, nicht in P1 — siehe §6.8).
- „belegt": `f.match("doc.*")` / `f.get("doc.<slot_key>.released")` (statt `has_document`).
- Ereignis-Nachweis: `f.match("event.QB1.*")` (statt `events(qb=…)`).

**Provenienz-Kette (Transparenz, 01-arch §3.3):** `Derivation.reason` wird mit
`f.provenance(fact_key)` (source/confidence) verknüpft → jede abgeleitete Aussage kennt ihre
Fakt-Herkunft.

**Schreiben:** `derive()`/`evaluate()` schreiben **nichts**. Materialisierbare Derivations
(`materializable=True`) gibt P2 als Liste zurück; P1 mappt sie via
`apply_derived_facts(db, org_id, derivations)` idempotent auf `set_fact(confidence='abgeleitet')`
— ein **separater** Schritt, nicht im `derive()`-Read (Pull-Ableitung; expliziter Nutzer-Wert gewinnt).

### 6.3 Antwort-Eingang (P4) — *provisorisch, in Abstimmung*
`derive()` erhält Antworten in einem quellen-agnostischen Zwischenformat (eine Normalisierung
*vor* der Engine, damit die Engine pur bleibt):

```python
@dataclass(frozen=True)
class IntakeQuestionAnswer:
    question_key: str
    input_kind: str                  # single|multi|scale|freetext_struct
    option_signals: tuple[str, ...]  # signale der GEWÄHLTEN optionen (roh, nicht aggregiert)
    freetext_present: bool
    chosen_actions: tuple[tuple[str, str], ...]   # (kind, target) je gewählter Option

# je Item: entweder intake ODER legacy-status
IntakeByItem  = dict[int, list[IntakeQuestionAnswer]]   # item_id → antworten
LegacyByItem  = dict[int, str | None]                   # item_id → status-string (A/B/C/D/ja/nein/…)
```
> Status: an `p4-intake` gesendet (P4 reicht Option-Signale roh durch; P2 aggregiert).

### 6.4 `item_signal()` — Signalquelle je Item (01-arch §4.2, Prioritätskette)

```python
def item_signal(item, intake_answers, legacy_status, *, scorable, rule_derivs) -> ItemReadiness:
    """Bestes verfügbares Signal eines Items, in dieser Priorität:
       1) Regel-Override (staff_quali / set_item_status:nz)         — höchste Prio
       2) intake_answers  → aggregate_signals über alle Fragen      (§6.5)
       3) legacy_status   → legacy_to_signal()  (vorhanden in engine)
       4) keine Antwort   → OFFEN (bewertbar) / NZ (nicht bewertbar)
       + 'belegt'-Anhebung (§6.6) + Begründung.
       scorable=False (QB4 beschreibend) → IMMER NZ (nie Lücke)."""
```
Nutzt die **vorhandenen** Helfer `legacy_to_signal`, `aggregate_signals`, `ItemReadiness`,
`is_severe_legacy` (D → `severe`, K.O.). Aggregation je `input_kind` (01-arch §4.3):
- `single`/`scale`: Signal der gewählten Option.
- `multi`: `aggregate_signals` (strengstes; `nz` nur wenn ausschließlich nz).
- `freetext_struct`: `teil` wenn Freitext vorhanden, sonst `offen`; angekreuzte Struktur-Häkchen
  (Optionen mit Signal `stark`) heben auf `stark`. Für `scorable=False` → immer `nz` (QB4).
- Item mit mehreren Fragen: strengstes Signal über alle Fragen.

### 6.5 `rules_engine.evaluate()` — Auswertung (01-arch §3.3, reihenfolge-unabhängig)

```python
def evaluate(facts: Facts, catalog: Catalog, *, pruefteil: str) -> RuleResult:
    """Iteriert EDGES + INFERENCE_RULES, sammelt Derivations mit Begründung.
       Feste Auswertungsreihenfolge (macht das Ergebnis reihenfolge-unabhängig):
         1. hide_aspect / leistung_relevanz   (WELCHE Items zählen)
         2. set_item_status:nz / answer_question (frage_frage)
         3. staff_quali / event_nachweis / doc_belegt  (Signal-Beiträge)
         4. require_document / suggest_prozess (To-do-Beiträge)
       Konfliktlösung deterministisch: explizit > inferiert > default;
       bei Signal-Konflikt gewinnt das STRENGSTE (max _RANK)."""
```
`RuleResult` indexiert Derivations nach `target` (item_code/aspect_code), damit `derive()` je Item
in O(1) seine Overrides/Belege/To-dos findet.

### 6.6 „belegt"-Status (01-arch §4.4)
Ein Item ist **belegt**, wenn ihm ein *freigegebenes* Dokument (`released_at != NULL`) zugeordnet
ist — via `readiness_answer_evidence` ODER `mappe_slots.item_codes`/`slot_key`-Pfad. Quelle sind
die `doc.*`-Fakten (P1 projiziert die Evidence/Slot-Verknüpfung dorthin): eine `doc_belegt`-
InferenceRule liest `f.match("doc.*")` bzw. `f.get("doc.<slot_key>.released")`. Belegt hebt `teil`
optisch auf „erledigt" und **entfernt das zugehörige Dokument-To-do**. Reine Entwürfe
(`status='entwurf'`, kein `released_at`) belegen **nicht** → To-do „prüfen & freigeben".

### 6.7 `derive()` — Signatur & Verhalten (Nachfolger `compute_scores`)

```python
def derive(catalog_tree, facts, intake_by_item, legacy_by_item, *, pruefteil) -> ReadinessResult:
    """Reine Funktion (kein IO). Schritte:
       1. rule_result = rules_engine.evaluate(facts, catalog_tree, pruefteil=pruefteil)
       2. relevante Items = catalog minus hide_aspect / set_item_status:nz   (§6.5 Stufe 1+2)
       3. je Item: item_signal(...) (§6.4) + belegt (§6.6) → DerivedItem
       4. QB-Ampel = qb_ampel(...)        (VORHANDEN in engine.py)
       5. Signal-Stränge trennen (Befund 4): ergebnis(QB1–3) / schutz(QB4) / qm(QB5)
       6. gesamt-Bereitschaftsgrad = Anteil (stark|belegt) an relevanten bewertbaren Items
       Begründungen werden je QB/Item mitgeführt."""
```
`build_action_plan(catalog_tree, facts, intake_by_item, legacy_by_item, rule_result, *, pruefteil)
-> ActionPlan` ist der Nachfolger von `build_gaps`: pro Item mit Signal in `{offen, teil-unbelegt}`
die Aktionen aus `chosen_actions` (P4) + Regel-Vorschläge (`require_document`/`suggest_prozess`),
gruppiert je QB, priorisiert (severe=0 → offen=1 → teil=2). Stärken-Liste parallel. Die vorhandenen
`Massnahme`/`ItemAction`/`ReadinessResult`-Dataclasses werden wiederverwendet/erweitert.

### 6.8 Beispielregeln je Bewertungstyp

**ABCD (personenbezogen, z. B. 1a QB1):** Legacy `status` → Signal via vorhandenem `legacy_to_signal`
(A→stark, B→teil, C/D→offen; D zusätzlich `severe=True` → K.O.-Maßnahme prio 0). Intake-Variante:
`single`-Frage „Wie halten Sie Risiken fest?" mit Optionen `stark/teil/offen` (QB1.2.1-Beispiel
01-arch §7.3).
```python
# event_nachweis (ABCD-Kontext, 1a QB1.3): dokumentierte Stürze → lebender Nachweis
EVENT_NACHWEIS_QB1_3 = InferenceRule(
    rule_id="event_nachweis.qb1_3.stuerze", scope="event_nachweis",
    applies_to=("QB1.3.*",), pruefteil="1a",
    evaluate=lambda f, c: ([Derivation("belegt", "QB1.3.1", True,
        reason="Sturzereignisse dokumentiert (Sturzprotokoll als lebender Nachweis).",
        source_rule="event_nachweis.qb1_3.stuerze")] if f.match("event.QB1.*") else []))
```

**binär (einrichtungsbezogen, 1a QB5 / 1b QB3 QM/Hygiene):** `ja→stark, nein→offen, tnz→nz`
(vorhanden in `_SIGNAL_TO_LEGACY["binaer"]`; kein „teilweise"). Referenz `staff_quali`:
```python
# staff_qualification_check → Referenz-InferenceRule (Verhalten identisch).
# Liest die strukturierte Mitarbeiterliste aus Facts; die §71/§53b-SCHWELLWERTE
# (460 UE / 160 UE / 2 J.) bleiben HIER (in P2), nicht in P1.
STAFF_QUALI_QB5_3_1 = InferenceRule(
    rule_id="staff_quali.qb5_3_1.leitung", scope="staff_quali",
    applies_to=("QB5.3.1",), pruefteil="1a",
    evaluate=lambda f, c: [_staff_quali_leitung(f.get("staff.members", []), "QB5.3.1")])
# _staff_quali_leitung(): prüft Funktion=leitung, primary_qualification, weiterbildung_ue>=460,
#   Berufserfahrung>=2J → status ok/warnung/fehlt; Mapping → signal: ok→stark, warnung→teil,
#   fehlt→offen (+ reason aus der Prüf-Message).
```
> Die heutige `check_for_item(item_code, org_id, db)` wird auf `Facts` umgestellt — sie liest
> `f.get("staff.members")` (list[dict]) statt direkter DB-Query; die Schwellwert-/Fachlogik
> (§71/§53b) bleibt unverändert in der P2-Regel. Verhalten bit-genau erhalten (regression-getestet,
> §10). Der AKI/pHKP-`filter_tree_for_org` wird zu den `hide_aspect`-EDGES.

**freitext (beschreibend/beratend, 1a QB4 / 1b QB2):** `scorable=False` → `item_signal` liefert
IMMER `NZ`; **nie Lücke** (Querschnitt-Befund 3, web-fachlich bestätigt). `build_action_plan`
erzeugt für QB4 *Hinweise/Anregungen*, keine To-dos mit „offen"-Prio. Behebt zugleich den im
Master-Synthese §3 genannten Bug „freitext-`offen` fälschlich als Gap" (in `build_gaps` heute
korrekt, in `derive()` durch `scorable`-Flag strukturell garantiert).

---

## 7. Frontend/UI

P2 ist Backend; liefert aber die **Datenverträge**, die das Frontend (Maßnahmenplan-Ansicht, P4/UI)
konsumiert:
- `ReadinessResult.readiness` → QB-Bereitschafts-Kacheln (Ampel + `verteilung` + `reason`-Tooltip
  „weil …"). **Keine Note**, Label „Bereitschaft" (Disclaimer wie heute).
- `ReadinessResult.straenge` → getrennte Strang-Anzeige (Ergebnis/Schutz/QM), D-Befund als K.O.-Badge.
- `ActionPlan` → „Das haben Sie schon" (Stärken, grün) + „Das richten wir gemeinsam ein" (To-dos
  mit Ein-Klick-Vorlage: `aktion.template_id` → bestehender `POST /api/generator/generate`).
> Konkrete Komponenten (`IntakeBlock`, Maßnahmenplan-Seite) liegen bei P4/UI; P2 stellt nur sicher,
> dass `template_id`/`reason`/`prioritaet` in den Strukturen vorhanden sind.

---

## 8. Wiederverwendung

| Bestand | Wiederverwendung in P2 |
|---|---|
| `readiness_engine.py` (Skelett) | **Keimzelle.** `STARK/TEIL/OFFEN/NZ`, `_RANK`, `signal_to_ampel`, `legacy_to_signal`, `is_severe_legacy`, `aggregate_signals`, `ItemReadiness`, `qb_ampel`, `_overall_ampel`, `DerivedItem/Massnahme/ItemAction/ReadinessResult` und das `derive()`-Grundgerüst sind **schon da** — P2 verdrahtet Facts/Regeln/Intake daran. |
| `readiness_service.compute_scores`/`build_gaps`/`_normalize_status`/`_ampel_from_abcd` | Referenz für Verhalten + Rückwärtskompatibilität; bleibt bis AP7 als Parallel-Pfad (Alt-API). Die korrekten Ampel-/Gap-Definitionen (unbeantwortet ≠ gelb; freitext nie Gap) werden in `derive()` übernommen. |
| `staff_qualification_check.py` | → Referenz-`InferenceRule` (scope `staff_quali`), Schwellwerte (`_LEITUNG_MIN_UE=460`, `_BETREUUNG_MIN_UE=160`, `_LEITUNG_MIN_YEARS`) bleiben; status→signal-Mapping ergänzt. |
| `checklist_repository.filter_tree_for_org` | → `hide_aspect`-EDGES (AKI/pHKP). Funktion bleibt bis AP-Umstellung als Fallback. |
| `item_template_map.template_ids_for_item` | Quelle für To-do-Vorlagen, wenn eine Intake-Option keine eigene `dokument:`-Aktion trägt (Fallback). |
| `mappe_slots` / `readiness_answer_evidence` | „belegt"-Pfad (§6.6) via `facts.has_document`. |

---

## 9. Akzeptanzkriterien

1. `derive()`, `build_action_plan()`, `rules_engine.evaluate()` sind **reine Funktionen** (kein
   DB/IO; alle DB-Zugriffe in der Vorbereitungsschicht).
2. **Gemischtes Assessment** (Item A intake-migriert, Item B Legacy) liefert eine konsistente
   QB-Ampel — beide Quellen auf dieselbe Signal-Skala normalisiert.
3. **Rückwärtskompatibilität:** `compute_scores`/`build_gaps`/`/gaps`/`qb_scores` bleiben befüllt
   und unverändert im Verhalten; `derive()`-Ampel ist deckungsgleich mit `_ampel_from_abcd` für
   reine Legacy-Assessments (Parity-Test).
4. **QB4 (freitext) ist NIE eine Lücke** und erzeugt kein „offen"-To-do (Querschnitt-Befund 3).
5. **D-Befund** ist `severe`, erzeugt eine Prio-0-Maßnahme und ist als K.O. im Strang „Ergebnis"
   markiert (Befund 4).
6. **AKI/pHKP-Gating** über EDGES blendet QB3.2/QB3.3 für 1a-Dienste ohne diese Leistung aus —
   verhaltensgleich zu `filter_tree_for_org` (Parity-Test).
7. **staff_quali-Parity:** die migrierte Regel liefert für identische Mitarbeiterstamm-Eingaben
   denselben Status (ok/warnung/fehlt) wie heute `check_for_item`.
8. **Jede** abgeleitete QB-Ampel/jedes To-do trägt ein nicht-leeres `reason`.
9. **Katalog-Code-Reconciliation:** ein Test stellt sicher, dass jeder im `item_template_map`/in
   den EDGES referenzierte `(pruefteil, code)` über `catalog_codes.resolve_item` auflösbar ist
   (keine toten Codes); 1b QB3 wird als QM/Hygiene erkannt, nicht als 1a-„ärztlich".
10. **Tote Vorlagen-Links** in `dokument:`-Aktionen/EDGES brechen einen Validierungstest gegen
    `document_generator.REGISTRY` ab.
11. `evaluate()` ist **reihenfolge-unabhängig** (Permutationstest der Regel-Liste → gleiches Ergebnis).

---

## 10. Teststrategie

Stil wie die bestehenden `compute_scores`-Tests (pytest, reine Funktionen, keine DB).

- **Unit — Signalquelle (`item_signal`):** alle Bewertungstypen × Quellen (intake single/multi/scale/
  freetext_struct; legacy A/B/C/D/ja/nein/tnz/None; scorable True/False; severe D).
- **Unit — Aggregation:** `multi` strengstes Signal; nur-nz → nz; freetext_struct teil/offen/stark.
- **Unit — EDGES:** jedes `predicate` (is_true/is_false/eq/gte/exists); Glob-Targets (`QB2.5.*`);
  pruefteil-Trennung (gleicher Code 1a≠1b).
- **Unit — InferenceRules:** staff_quali (ok/warnung/fehlt → stark/teil/offen) gegen `FakeFacts`;
  event_nachweis; doc_belegt (released vs. entwurf).
- **Unit — `rules_engine.evaluate`:** Konfliktlösung (explizit>inferiert>default; strengstes Signal);
  Reihenfolge-Permutationstest (AK 11).
- **Unit — `derive`/`build_action_plan`:** QB-Ampel-Aggregation; D=severe Prio-0; QB4 nie Lücke;
  belegt entfernt To-do; Strang-Trennung.
- **Parity/Regression (kritisch):** `derive()` vs. `compute_scores()` für reine Legacy-Assessments
  (Snapshot-Vergleich der QB-Ampeln, AK 3); migrierte `staff_quali`-Regel vs. `check_for_item` (AK 7);
  EDGES-Gating vs. `filter_tree_for_org` (AK 6).
- **Validierung (CI-Gate):** `dokument:`-Targets ⊂ `REGISTRY`-IDs (AK 10); `catalog_codes`-Auflösung
  aller referenzierten Codes (AK 9).
- **Fixtures:** `FakeFacts` (in-memory dict mit `get/has/match/provenance` über das `values`-dict)
  ersetzt P1 im Test; synthetische `IntakeQuestionAnswer`-Listen ersetzen P4 → P2-Tests laufen
  unabhängig vom Fortschritt von P1/P4.

---

## 11. Aufwand

**Gesamt: L (≈ 6–8 PT)** — entspricht `01-architektur` AP3 (5–7 PT) plus dem Reconciliation-Anteil
des Querschnitt-Befunds 1.

| Teil | Größe | PT |
|---|---|---|
| `catalog_codes.py` (Reconciliation, §4.2) + Validierungstests | S | 1 |
| `edges.py` + `inference.py` (Format + Referenz-Regeln: staff_quali, AKI/pHKP, event/doc) | M | 2 |
| `rules_engine.evaluate` (Reihenfolge, Konfliktlösung) + Tests | M | 1.5 |
| `item_signal` + `derive` + `build_action_plan` (auf vorhandenem Skelett) + Tests | M | 2 |
| Parity-/Regression-Tests (vs. compute_scores / check_for_item / filter_tree) | S–M | 1 |
| API-Mapping (Schemas für `readiness`/`plan`) — geteilt mit API-Layer | S | 0.5 |

Kritischer Pfad: P1 (`Facts`) + P4 (Antwort-Format) müssen die Schnittstellen (§6.2/§6.3) bestätigen,
bevor `derive()` final verdrahtet wird; bis dahin Entwicklung gegen Fakes.

---

## 12. Risiken

| Risiko | Wirkung | Gegenmaßnahme |
|---|---|---|
| **Schnittstellen-Drift** zu P1/P4 (Facts-/Antwort-Format ändert sich) | Engine bricht | Programmierung gegen `Protocol`/Zwischenformat + Fakes; Schnittstellen früh abgestimmt (gesendet); nur das Adapter-Layer ändert sich. |
| **Verhaltens-Regression** ggü. heutiger Ampel/Gap-Logik | Live-Produkt ändert sich unbemerkt | Parity-Tests (AK 3/6/7) als CI-Gate; Alt-Pfad bleibt parallel bis AP7. |
| **Falsche Code↔Taxonomie-Abbildung** (1b QB3=QM, AKI/pHKP) | Gating/Auto-Befüllung greift ins Leere | `catalog_codes` als Single Source + Auflösungs-Test (AK 9); Master-Synthese §9 als Referenz. |
| **Reihenfolge-Abhängigkeit** der Regeln | nicht-deterministische Ampel | feste Auswertungs-Stufen (§6.5) + Permutationstest (AK 11). |
| **Fachliche Fehlwertung** der Signal-Zuordnung | falsche Bereitschaft | Signal-Zuordnung ist Inhalt der QB-Spuren + Experten-Review (nicht P2); P2 garantiert nur Begründungs-Pflicht (AK 8). |
| **Tote Vorlagen-Links** | Ein-Klick-Aktion ins Leere | REGISTRY-Validierungstest (AK 10). |
| **SQLite-Test vs. Postgres-Prod** | nur in Vorbereitungsschicht relevant | Engine ist DB-frei; Vorbereitungsschicht folgt bestehenden Repo-Konventionen. |

---

## 13. Out-of-scope

- **Intake-Schema, `PUT …/intake`, `IntakeBlock`-UI** → P4.
- **`facts_service`/`Facts`-Implementierung, `org_facts`-Migration, `GET /api/org/facts`** → P1.
- **Inhaltliche `item_template_map`-Bugfixes** (1b-QB2→Gewaltschutz, `QB2.5.3` etc.) und
  fachliche Katalog-Korrekturen (QB1-Skalen, QB5-Intervalle, §-Anker) → **AP0** (Sofort-Fixes).
  P2 validiert nur strukturell gegen `catalog_codes`/`REGISTRY`.
- **intake-Inhalte (YAML je Item, Signal-Zuordnung je Option)** → AP5-Rollout / QB-Spuren.
- **Report-PDF / Dashboard-Redesign**, Deprecaten der `qb_scores`-Felder → AP7.
- **Leistungs-Relevanz 3-stufig scharf, Leitlinien-Kopplung, prefill** → AP6 (P2 legt nur das
  Regel-Format `leistung_relevanz` an; die scharfen Regeln je QB kommen in AP5/AP6).
- **Laufzeit-Regel-Editor / Regel-DB-Tabelle** — bewusst nicht (Registry-first, §3.2 dort).
