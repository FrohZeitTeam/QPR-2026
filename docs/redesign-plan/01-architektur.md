# 01 — Technische Architektur & Umsetzungsplan: Intelligentes vernetztes QM-System

> Planungsdokument der Architektur-Spur. Liest `00-uebersicht.md` (Design-Regeln) und
> `qpr-readiness-redesign-konzept.md` (Vision) als verbindlichen Rahmen. **Nur Plan, kein Code,
> keine Migration.** Implementierung erst nach Synthese & Freigabe.
>
> Leitsatz: **„Realität einmal erfassen → das System baut & pflegt die prüfungsfertige QM-Welt."**

## 0. Architektur-Leitentscheidungen (kurz)

1. **Additiv & rückwärtskompatibel.** Der heutige `checklist_items`/`readiness_answers`-Pfad
   bleibt vollständig funktionsfähig. Neue Strukturen liegen *neben* den alten; Items ohne
   intake-Schema rendern und werten exakt wie heute (Fallback). Kein Big-Bang-Drop.
2. **Single Source of Truth = Profil-Speicher („facts").** Jede erfasste Tatsache (Stammdaten,
   Leistung, Mitarbeiter, Software, intake-Antwort) lebt genau einmal. Alles andere
   (Bereitschaft, Relevanz, „belegt", To-dos, Doku-Köpfe) wird **abgeleitet**, nicht gespeichert.
3. **Deklarativ vor imperativ.** Verknüpfungen (Fakt→Frage/Dokument/Prozess/Status) und
   Inferenzregeln sind **Daten** (Registry/Tabellen + YAML), keine if-Kaskaden im Code. Die
   heute hartcodierte `staff_qualification_check.py`-Logik wird als *Referenz-Regelimplementierung*
   in dieses generische Modell überführt.
4. **Ableitung ist eine reine Funktion.** Wie `compute_scores()` heute: `derive(facts, catalog,
   rules) -> readiness`. Kein verstecktes IO, voll unit-testbar, transparent (jede abgeleitete
   Aussage kennt ihre Begründungskette).
5. **Generierung & Mappe bleiben Bestand.** `document_generator.REGISTRY`, `item_template_map`,
   `mappe_slots` und der Generierungs→Evidence→`released_at`/`slot_key`-Kreis existieren bereits
   und werden *wiederverwendet*, nicht ersetzt. Die intake-Aktionen koppeln daran an.

---

## 1. Datenmodell für intake-Fragen

### 1.1 Heutiger Stand (Ausgangspunkt)

`checklist_versions` → `checklist_aspects` (mit `bewertungstyp` ∈ {ABCD, binaer, freitext},
`auftragsabhaengig`, `filter_hinweis`) → `checklist_items` (`item_code`, `text`, `help_text`,
`evidence_hint`, `sort_order`). Antworten: `readiness_answers` (`status` als String aus dem
`bewertungstyp`-Bucket, `note`, `negative_folgen`) + `readiness_answer_evidence` (Dokument-Links).
Scoring leitet aus `status` eine Ampel/Score ab.

**Geburtsfehler (laut Konzept):** `status` ist eine *Selbstnote* (A/B/C/D bzw. ja/nein),
generisch je Aspekt, subjektiv. Das neue Modell ersetzt die Selbstnote durch
**fragenspezifische Tatsachen-Optionen**, aus deren `signal` das System die Bereitschaft ableitet.

### 1.2 Neue Tabellen (additiv, global/katalog-seitig)

Drei neue Katalog-Tabellen hängen an `checklist_items` (1:n) bzw. an einer intake-Frage. Sie sind
**global** (nicht org-scoped), wie der übrige Katalog, und versionsgebunden über das Item.

```
intake_questions          (Frage je Item; 1..n Fragen pro checklist_item)
  id                  PK
  item_id             FK → checklist_items.id  (ondelete CASCADE), index
  question_key        str(32)   # stabiler Schlüssel, z. B. "risiko_erfassung"
  prompt              text      # objektive Frage ("Wie halten Sie Risiken fest?")
  help_text           text|null
  input_kind          str(16)   # "single" | "multi" | "scale" | "freetext_struct"
  sort_order          int
  fact_key            str(64)|null   # an welchen Profil-Fakt diese Antwort schreibt (§2.4)
  required            bool default false
  UNIQUE(item_id, question_key)

intake_options            (fragenspezifische Antwortoption)
  id                  PK
  question_id         FK → intake_questions.id (ondelete CASCADE), index
  option_key          str(40)   # stabil, z. B. "standardformular"
  label               text      # neutrale Tatsachenaussage (KEINE "Versager"-Option)
  signal              str(8)    # CHECK in ('stark','teil','offen','nz')
  sort_order          int
  is_default_nz       bool default false   # markiert die "nicht zutreffend"-Option
  helptext            text|null
  UNIQUE(question_id, option_key)

intake_option_actions     (0..n Folge-Aktionen je Option)
  id                  PK
  option_id           FK → intake_options.id (ondelete CASCADE), index
  action_kind         str(12)   # CHECK in ('dokument','prozess','nachweis')
  target              str(120)  # dokument: <template_id> | prozess: <Kurzhinweis> | nachweis: <was>
  sort_order          int
```

**Mapping der Design-Regel (00-uebersicht §4):**
- `signal ∈ {stark, teil, offen, n.z.}` → `intake_options.signal` (Enum `nz` für „n.z.", da
  Punkte in DB-Enums unschön sind; UI zeigt „n. z.").
- `aktionen[] ∈ {dokument:<template_id>, prozess:<text>, nachweis:<was>}` → `intake_option_actions`
  (eine Zeile je Aktion; `action_kind` + `target`). `dokument:<template_id>` referenziert
  bewusst **lose** auf `document_generator.REGISTRY[*].id` (kein FK — REGISTRY ist Code, kein
  Tabellen-Stamm; Validierung beim Seed, §7.4).

**`input_kind`-Semantik:**
- `single` — genau eine Option (Radio); der häufigste Fall (vgl. QB1.2.1-Beispiel).
- `multi` — Mehrfachauswahl (Checkboxen); Signal = bestes/strengstes der gewählten Optionen
  (Aggregationsregel in §4.3).
- `scale` — geordnete Optionen als Intervall-/Häufigkeitsskala (z. B. „in welchen Abständen?"
  [bei Veränderung · feste Intervalle · anlasslos · nicht festgelegt]).
- `freetext_struct` — Freitext **plus** optionale Struktur-Häkchen (`intake_options` mit
  Aktionen, aber ohne harte Signal-Wertung; QB4/QB2 1a/1b, Konzept §3C). Der Inhalt *ist* die
  Information; Signal entsteht nur aus angekreuzten Häkchen, sonst neutral.

### 1.3 Neue Antwort-Tabelle (tenant-scoped)

```
intake_responses          (Antwort eines Assessments auf eine intake_question)
  id                  PK
  org_id              FK → organizations.id (RESTRICT), index
  assessment_id       FK → readiness_assessments.id (CASCADE), index
  question_id         FK → intake_questions.id (RESTRICT), index
  selected_option_ids JSON          # [int]  (single → 1 Eintrag; multi → n)
  scale_value         int|null      # für input_kind=scale (Index in Optionsreihenfolge)
  freetext            text|null     # für freetext_struct / Notiz
  derived_signal      str(8)|null   # gecachtes Aggregat-Signal (Audit/Anzeige; Quelle bleibt Optionen)
  answered_by_user_id FK → users.id, null
  answered_at         datetime|null
  created_at / updated_at
  UNIQUE(assessment_id, question_id)
```

> **Warum eine neue Antwort-Tabelle statt `readiness_answers` umzubauen?**
> `readiness_answers` trägt einen einzelnen `status`-String je Item — das passt nicht für
> 1..n Fragen je Item mit Mehrfachoptionen. Eine eigene Tabelle hält das Modell sauber,
> die Alt-Tabelle unangetastet (echte Rückwärtskompatibilität) und erlaubt die
> Koexistenz „migriertes Item → intake_responses / nicht-migriertes Item → readiness_answers"
> in **einem** Assessment. Die `readiness_answer_evidence`-Verknüpfung wird wiederverwendet,
> indem generierte Dokumente weiterhin per `readiness_repository.add_evidence` an die (für
> migrierte Items synthetisch geführte) Antwort gehängt werden — siehe §4.5.

### 1.4 Koexistenz: „migriert" vs. „nicht migriert"

Pro `checklist_item` gilt:
- **Hat das Item ≥1 `intake_questions`-Zeile** → es ist *intake-migriert*. Frontend rendert den
  intake-Block (fragenspezifische Optionen), Antworten gehen nach `intake_responses`, das Signal
  kommt aus den Optionen.
- **Sonst** → *Legacy*. Frontend rendert wie heute `StatusSelector` (ABCD/binaer/freitext),
  Antworten gehen nach `readiness_answers`. Scoring nutzt den heutigen Pfad.

Der Katalog-Endpoint liefert je Item ein Flag `intake: {questions:[…]} | null`. Die
Ableitungs-Engine (§4) behandelt beide Quellen einheitlich, indem sie sie auf ein gemeinsames
**`ItemReadiness`**-Zwischenformat (Signal-Verteilung je Item) normalisiert.

---

## 2. Profil-Speicher („facts") — Single Source of Truth

### 2.1 Zielbild

Die Org-Wahrheit ist heute über mehrere Tabellen verstreut (`organizations` = Stammdaten +
Leistungsflags, `staff_members` = Personal, `documents` = Nachweise, `events` = Ereignislog,
`readiness_answers` = Antworten). Das ist gut normalisiert, aber **nicht einheitlich abfragbar**
und nicht als „ein Fakt = ein Ort" modelliert.

**Entscheidung: hybrider Profil-Speicher.** Bestehende starke Tabellen bleiben die *primären*
Fakten-Quellen (sie sind bereits normalisiert, validiert, UI-gebunden). Darüber legen wir eine
**dünne Fakten-Sicht + eine generische Fakten-Tabelle** für alles, was heute kein eigenes Modell
hat (v. a. intake-Antworten als Fakten, freie Profil-Merkmale wie „nutzt Software X").

### 2.2 Fakten-Quellen (Übersicht)

| Fakten-Domäne | Primärquelle (Bestand) | fact_key-Präfix |
|---|---|---|
| Stammdaten (Name, IK, Leitung, Software …) | `organizations` (Spalten) | `org.*` |
| Angebotene Leistungen / Spezialleistungen | `organizations.offers_aki/offers_phkp` + neue Flags (§2.5) | `leistung.*` |
| Mitarbeiter / Qualifikationen / Funktionen | `staff_members` | `staff.*` |
| Software / Digitalisierung | `organizations.pflegesoftware` | `org.pflegesoftware` |
| Erzeugte/erfasste Dokumente (Nachweise) | `documents` (`slot_key`, `released_at`, `bound_template_id`) | `doc.*` |
| Ereignisse (Stürze, Beschwerden, Gewalt) | `events` | `event.*` |
| intake-Antworten (objektive Praxis) | `intake_responses` | `intake.*` |
| Ausgewählte Leitlinien | `leitlinien_library` (Auswahl, §2.6) | `leitlinie.*` |

### 2.3 Generische Fakten-Tabelle (für „heimatlose" Fakten)

```
org_facts                 (normalisierte Org-Wahrheit; key/value, append-aktualisierbar)
  id                  PK
  org_id              FK → organizations.id (CASCADE), index
  fact_key            str(64)   # z. B. "leistung.medikamentengabe", "digital.dokumentation"
  value_json          JSON      # bool | str | number | {label,…}  (typ je fact_key definiert)
  source              str(16)   # CHECK ('intake','stammdaten','staff','event','doc','manuell','inferiert')
  source_ref_id       int|null  # optionale Referenz (z. B. intake_response.id)
  confidence          str(8)    # CHECK ('explizit','abgeleitet')  (für Transparenz/Override)
  valid_at            datetime
  created_at / updated_at
  UNIQUE(org_id, fact_key)      # ein Fakt = ein Ort
```

`org_facts` ist **kein Ersatz** für die Primärtabellen, sondern (a) Heimat für Fakten ohne
eigenes Modell und (b) **materialisierte/inferierte** Fakten (z. B. „leistung.behandlungspflege =
true", abgeleitet aus QB3-intake), damit Regeln gegen *einen* Lookup laufen. Inferierte Fakten
tragen `confidence='abgeleitet'`; ein expliziter Nutzer-Override (`confidence='explizit'`) gewinnt
immer.

### 2.4 Fakten-Service & Schnittstelle

Ein neuer `facts_service` (reine Lese-Assemblierung + gezielte Schreibhelfer) bündelt den Zugriff:

```python
# app/services/facts_service.py  (Skizze)

def get_facts(db, org_id: int) -> Facts:
    """Assembliert die vollständige Org-Wahrheit aus allen Quellen in EIN dict-artiges
    Facts-Objekt. Keine Magie: liest organizations, staff_members, documents, events,
    intake_responses, org_facts und projiziert sie auf flache fact_keys."""

def set_fact(db, org_id, fact_key, value, *, source, source_ref_id=None,
             confidence="explizit") -> None:
    """Upsert in org_facts (ein Fakt = ein Ort). Respektiert explizit > abgeleitet."""

def facts_from_intake(db, org_id, assessment_id) -> None:
    """Projiziert intake_responses → org_facts (über intake_questions.fact_key).
    Wird nach jedem Antwort-Upsert getriggert (Konsistenz, §3.4)."""
```

`Facts` ist eine schlanke Hülle (Dataclass/dict) mit Helfern wie `f.get("leistung.aki")`,
`f.staff_with_function("leitung")`, `f.has_document(slot_key=…)`, `f.events(qb="QB1")`. Die
Engine (§4) und der Dokument-Generator (`_build_context`) konsumieren **dieselbe** `Facts`-Quelle
→ Doku-Köpfe und Bereitschaft stammen garantiert aus derselben Wahrheit.

### 2.5 Leistungsspektrum als erste Klasse (statt nur 2 Bool-Flags)

Heute: `organizations.offers_aki`, `offers_phkp`. Für Leistungs→Relevanz (§3.2) brauchen wir
einen kleinen, erweiterbaren Leistungskatalog. Zwei Optionen:

- **(A) Weitere Bool-Spalten** an `organizations` (wie offers_aki) — minimal-invasiv, aber starr.
- **(B, empfohlen) `org_facts` mit `fact_key='leistung.<key>'`** + ein deklarativer
  `LEISTUNGS_KATALOG` (Registry) mit {key, label, betrifft_qbs/aspekte/items}. Neue Leistungen
  ohne Migration. `offers_aki/offers_phkp` bleiben als Bestands-Spalten und werden in `Facts`
  auf `leistung.aki`/`leistung.phkp` gespiegelt (Rückwärtskompatibilität des AKI/pHKP-Filters).

→ **Empfehlung B**, mit Spiegelung der zwei Alt-Flags.

### 2.6 Leitlinien-Auswahl persistieren

`leitlinien_library.py` liefert Ressourcen je Item, aber die *Auswahl* einer Leitlinie durch den
Dienst ist heute nicht persistiert. Für „ausgewählte Leitlinie beantwortet die ‚aktuelle
Leitlinien?'-Frage" (Konzept §6a) wird die Auswahl als Fakt geführt: `org_facts` mit
`fact_key='leitlinie.<item_code>'` → `value_json={resource_id, version, selected_at}`.

---

## 3. Verknüpfungs-/Regelschicht

### 3.1 Zwei Arten von Wissen

1. **Kanten (Verknüpfungen)** — statische, deklarative Beziehungen
   `fakt → (frage | dokument | prozess | item-status)`. Beispiel: „Fakt `leistung.aki=false`
   → blendet Aspekt QB3.2 aus" (das ist heute der hartcodierte AKI/pHKP-Filter).
2. **Inferenzregeln** — Bedingung→Folgerung über Fakten/Antworten:
   - Frage↔Frage („keine Medikamentengabe → alle Medikamenten-Items n.z.")
   - Leistung→Relevanz („bietet keine Behandlungspflege → QB3 entfällt")
   - Mitarbeiter→Qualifikationsfrage (heute `staff_qualification_check.py`)
   - Ereignis→Item-Nachweis („3 dokumentierte Stürze → QB1.3 lebender Nachweis")
   - Dokument→„belegt" („Vorlage X erzeugt+freigegeben → Item Y belegt")

### 3.2 Speicherung: Registry-first, Tabelle-optional

**Entscheidung:** Regeln und Kanten werden **deklarativ als Code-Registry** (Python-Dataclasses,
wie `REGISTRY`/`MAPPE_SLOTS`/`item_template_map`) geführt — versioniert mit dem Code, im PR
review-bar, testbar, kein Laufzeit-Editor nötig (Inhaber pflegt keine Regeln zur Laufzeit). Eine
DB-Tabelle wäre Overhead ohne Editor. Optional kann der Seed die Kanten zusätzlich in eine
read-only-Tabelle materialisieren (nur falls das Frontend sie generisch ausliefern muss).

```python
# app/services/rules/edges.py  (Skizze — deklarative Kanten)

@dataclass(frozen=True)
class FactEdge:
    when_fact: str                 # fact_key
    predicate: str                 # "is_false" | "is_true" | "eq" | "gte" | "exists"
    arg: object | None             # Vergleichswert
    effect_kind: str               # "hide_aspect" | "set_item_status" | "unlock_question"
                                   #   | "answer_question" | "require_document" | "suggest_prozess"
    target: str                    # aspect_code | item_code | question_key | template_id | text
    reason: str                    # menschenlesbare Begründung (Transparenz!)

EDGES: list[FactEdge] = [
    FactEdge("leistung.aki",  "is_false", None, "hide_aspect", "QB3.2",
             reason="Außerklinische Intensivpflege wird nicht angeboten."),
    FactEdge("leistung.phkp", "is_false", None, "hide_aspect", "QB3.3",
             reason="Psychiatrische häusliche Krankenpflege wird nicht angeboten."),
    FactEdge("leistung.medikamentengabe", "is_false", None, "set_item_status:nz",
             "QB2.5.*", reason="Keine Medikamentengabe vereinbart → Items n. z."),
    # …
]
```

```python
# app/services/rules/inference.py  (Skizze — Inferenzregeln)

@dataclass(frozen=True)
class InferenceRule:
    rule_id: str
    scope: str                     # "frage_frage" | "leistung_relevanz" | "staff_quali"
                                   #   | "event_nachweis" | "doc_belegt"
    applies_to: tuple[str, ...]    # item_codes/aspect_codes/question_keys (Glob erlaubt)
    evaluate: Callable[[Facts, Catalog], list[Derivation]]
    # evaluate ist eine reine Funktion; gibt 0..n Derivations zurück
    #   (Signal-Override, Status, "belegt", Nachweis-Vorschlag) MIT Begründung.
```

> **Migration der bestehenden Logik:** `staff_qualification_check.check_for_item()` wird zur
> Referenz-`InferenceRule` (scope=`staff_quali`), die statt eines UI-Panels eine `Derivation`
> mit Signal (ok→stark, warnung→teil, fehlt→offen) + `reason` zurückgibt. Verhalten bleibt
> identisch; nur die *Schnittstelle* wird generisch. Der AKI/pHKP-Filter
> (`checklist_repository.filter_tree_for_org`) wird zur `hide_aspect`-Kante.

### 3.3 Auswertung (Evaluator)

Ein `rules_engine.evaluate(facts, catalog) -> RuleResult`:
- iteriert `EDGES` und `INFERENCE_RULES`,
- sammelt **Derivations** (eine je Folgerung) mit Feldern
  `{kind, target, value, reason, source_rule}`,
- löst Konflikte deterministisch (strengstes Signal gewinnt; expliziter Nutzer-Input >
  inferiert > default),
- ist **reihenfolge-unabhängig** durch eine feste Auswertungsreihenfolge:
  1. Leistung→Relevanz / hide_aspect (bestimmt, *welche* Items überhaupt zählen),
  2. Frage↔Frage (`answer_question`/`set_item_status:nz`),
  3. staff_quali / event_nachweis / doc_belegt (Signal-Beiträge),
  4. require_document/suggest_prozess (To-do-Beiträge).

Begründungen werden mitgeführt → die Ergebnis-Ansicht kann jede grüne/gelbe Kachel mit „weil …"
erklären (objektiv & transparent, Design-Regel 1).

### 3.4 Konsistenz halten (Reaktivität)

Wann wird neu abgeleitet? **Pull, nicht Push** (kein Event-Bus nötig für MVP): Die Ableitung
(§4) läuft synchron bei jedem Lesen der Auswertung — wie heute `build_assessment_detail` bei
jedem GET neu rechnet. Schreibtrigger, die Fakten ändern (intake-Antwort, Mitarbeiter,
Leistungsflag, Dokument generiert/freigegeben, Ereignis), rufen zusätzlich
`facts_service.facts_from_intake`/`set_fact`, damit `org_facts` aktuell ist. Da nichts
abgeleitetes persistiert wird, gibt es keine Stale-Caches; „ändert sich ein Fakt → abhängige
Antworten/Dokumente markieren sich neu" entsteht automatisch beim nächsten Read.

---

## 4. Ableitungs-Engine (ersetzt readiness_service-Scoring)

### 4.1 Aufgabe

Aus **Options-Signalen** (§1) + **Fakten/Regeln** (§2/§3) berechnet die Engine objektiv:
- **Item-Signal** je Item (stark/teil/offen/nz) — aus intake-Optionen ODER (Legacy) aus `status`.
- **Relevanz** je Item/Aspekt (zählt es? oder durch Leistung/Frage↔Frage n.z.?).
- **„belegt"-Status** je Item (gibt es ein freigegebenes Dokument/Nachweis dafür?).
- **Bereitschafts-Ampel je QB** (Aggregat der Item-Signale relevanter Items).
- **To-do-/Maßnahmenliste** (jede Lücke → konkrete Aktion mit Vorlage/Prozess/Nachweis).

### 4.2 Signal-Quelle je Item (Vereinheitlichung)

```python
# app/services/readiness_engine.py  (Skizze)

# Signal-Skala (ersetzt A/B/C/D als interne Wertung):
SIGNAL_RANK = {"stark": 0, "teil": 1, "offen": 2}   # nz = ausgeschlossen

def item_signal(item, intake_resp, legacy_status, facts, rule_result) -> ItemSignal:
    """Liefert das Signal eines Items aus der besten verfügbaren Quelle:
       1) Regel-Override (z. B. staff_quali / set_item_status:nz)  — höchste Prio
       2) intake_responses (Aggregat über gewählte Optionen, §4.3)
       3) Legacy readiness_answers.status → gemappt (A→stark, B→teil, C/D/offen→offen,
          entfaellt/tnz/nicht_zutreffend→nz; ja→stark, nein→offen)
       4) keine Antwort → offen
       + 'belegt'-Anhebung (§4.4) und Begründung."""
```

So bleibt **dasselbe Aggregations- und Anzeigemodell** für migrierte und Legacy-Items — das
Frontend und der Report müssen nicht zwei Welten kennen. Das alte
`compute_scores()`/`_normalize_status` wird durch `readiness_engine.derive()` abgelöst, der
Legacy-Mapping-Pfad bleibt als Fallback erhalten.

### 4.3 Aggregation je Frage / je Item

- **single/scale:** Signal = Signal der gewählten Option.
- **multi:** Signal = **strengstes** Signal der gewählten Optionen
  (`max` über `SIGNAL_RANK`); `nz`-Optionen zählen nur, wenn ausschließlich nz gewählt.
- **freetext_struct:** Default-Signal `teil` wenn Freitext vorhanden, sonst `offen`; angekreuzte
  Struktur-Häkchen heben auf `stark`. (Konzept §3C: kein „erfüllt/offen" erzwingen — neutral.)
- **Item mit mehreren Fragen:** Item-Signal = strengstes Signal über alle Fragen des Items.

### 4.4 „belegt"-Status (Kreis schließt sich)

Ein Item gilt als **belegt**, wenn ihm ein **freigegebenes** Dokument (`released_at != NULL`)
zugeordnet ist — direkt über `readiness_answer_evidence` ODER über den `slot_key`/`item_codes`-Pfad
aus `mappe_slots` (ein Slot kennt seine `item_codes`). „belegt" hebt ein `teil`-Signal optisch auf
„stark/erledigt" an und entfernt das zugehörige To-do (das Dokument-To-do ist erfüllt). Reine
Entwürfe (`status='entwurf'`, `released_at IS NULL`) belegen **nicht** — sie erscheinen als
„Entwurf erzeugt, bitte prüfen & freigeben" (offener Folgeschritt).

### 4.5 Bereitschaft je QB (Ampel) + Gesamt

```python
def derive(catalog_tree, facts, intake_by_q, legacy_by_item, rule_result) -> ReadinessResult:
    """Reine Funktion (kein IO) — Nachfolger von compute_scores().
    Pro QB:
      relevante Items = alle minus (nz durch Leistung/Frage↔Frage/Option)
      verteilung   = Counter(item_signal) über relevante Items
      bereitschaft = 'gruen' wenn keine offen & keine teil-mit-To-do
                     'gelb'  wenn nur teil/belegbar offen
                     'rot'   wenn harte offen (kein Vorgehen) vorhanden
                     'n/a'   wenn keine relevanten Items
    Gesamt: keine Pseudo-Note; 'Bereitschaftsgrad' = Anteil starker+belegter relevanter Items.
    """
```

**Wichtig (Framing, Konzept §6.3):** Nach außen heißt das **„Bereitschaft"**, nicht „Note".
Keine A/B/C/D-Aggregation als Qualitätsurteil. Die Ampel bleibt intern fürs MD-Prep, beschriftet
als Bereitschaftsgrad. Das deckt sich mit dem heutigen Disclaimer im Frontend
(„keine Qualitätsnote – die A–D-Bewertung trifft später der MD").

### 4.6 To-do-/Maßnahmenliste (ersetzt `build_gaps`)

```python
def build_action_plan(catalog_tree, facts, …, rule_result) -> ActionPlan:
    """Pro relevantem Item mit Signal in {offen, teil-unbelegt}:
       sammle Aktionen aus den gewählten/empfohlenen intake_option_actions
       (dokument:<template_id> | prozess:<text> | nachweis:<was>),
       plus Regel-Vorschläge (require_document/suggest_prozess).
    Gruppiert nach QB; je To-do:
       {item_code, titel, warum (reason), aktion_typ, template_id?, prozess_text?,
        nachweis_text?, prioritaet}  — Ein-Klick-fähig (template_id → /api/generator/generate).
    Stärken-Liste parallel: Items mit Signal 'stark' oder 'belegt' (+ lebende Event-Nachweise)."""
```

Das ersetzt `readiness_service.build_gaps` durch eine **handlungsorientierte** Struktur
(„Stärken" + „To-dos mit Vorlage"), statt einer reinen Lückenliste. Der bestehende
`item_template_map`/Generator-Pfad wird für die Ein-Klick-Vorlagen wiederverwendet — die
intake-Aktion `dokument:<template_id>` ist nur eine *präzisere* Quelle als das item→QB-Mapping.

---

## 5. API (neue/geänderte Endpoints)

Konvention bleibt: `/api/...`, org-scoped, Pydantic-Schemas, `public_token`-Auflösung. Neue
Felder werden **additiv** an bestehende Responses gehängt → bestehende Clients brechen nicht.

### 5.1 Katalog (intake-Fragen mitliefern)

- `GET /api/catalog/active` — **erweitert**: jedes Item bekommt optional
  `intake: { questions: [{ question_key, prompt, help_text, input_kind, required,
  options: [{ option_key, label, signal, is_default_nz, actions:[{kind,target}] }] }] } | null`.
  Items ohne intake liefern `intake: null` (Frontend-Fallback auf StatusSelector).
  Felder additiv → bestehende Felder (`bewertungstyp` etc.) bleiben.

### 5.2 Antworten (intake)

- `PUT /api/readiness/assessments/{ref}/intake/{question_id}` — **neu**. Body:
  `{ selected_option_ids: int[], scale_value?: int, freetext?: string }`. Validiert: Optionen
  gehören zur Frage; Frage gehört zur Katalogversion des Assessments; Assessment nicht
  completed/archived (wie heute). Persistiert `intake_responses`, triggert
  `facts_service.facts_from_intake`. Response: gespeicherte Antwort + `derived_signal`.
- `PUT /api/readiness/assessments/{ref}/answers/{item_id}` — **bleibt** (Legacy-Items).

### 5.3 Abgeleitete Auswertung

- `GET /api/readiness/assessments/{ref}` — **erweitert**: zusätzlich zur heutigen `qb_scores`-
  Struktur ein neues Feld `readiness: { qb: {QBx: {bereitschaft, verteilung, relevante_items,
  belegte_items}}, gesamt: {bereitschaftsgrad, ampel}, framing:"bereitschaft" }`. Übergangsweise
  bleiben `overall_score`/`qb_scores` befüllt (alte UI/Report funktionieren bis Phase 5).
- `GET /api/readiness/assessments/{ref}/plan` — **neu** (Nachfolger von `/gaps`). Liefert
  `ActionPlan`: `{ staerken: [...], todos_by_qb: {QBx: [todo]}, total_todos }`. `/gaps`
  bleibt als Alias erhalten, bis das Frontend umgestellt ist.

### 5.4 Fakten / Vernetzung (optional, für Transparenz & Vorbefüllung)

- `GET /api/org/facts` — **neu** (read-only): die assemblierte `Facts`-Sicht (für „auto-befüllt
  aus Stammdaten/Mitarbeiter"-Anzeige im Wizard). Sensible Felder werden gefiltert.
- Vorbefüllung selbst braucht **keinen** eigenen Endpoint: Der Katalog-Endpoint kann je intake-
  Frage ein `prefill: {option_key|value, source, reason}` mitliefern, das aus `Facts` + Regeln
  stammt (z. B. QB5.3-Qualifikationsfragen aus `staff_members`). Das Frontend zeigt die
  Vorbelegung mit Herkunftshinweis und lässt sie bestätigen/ändern.

### 5.5 Generierung (unverändert nutzbar)

- `POST /api/generator/generate` — **bleibt**. Die intake-Aktion `dokument:<template_id>` ruft
  exakt diesen Endpoint mit `template_id` + `assessment_id` (+ optional einer synthetischen
  `answer_id` für Legacy-Evidence). Der bestehende Generierungs→Evidence-Kreis (§3.4 im Code)
  schließt sich. Für migrierte Items wird Evidence über `intake_responses`↔Dokument geführt
  (kleine Erweiterung von `add_evidence`, §6.6 in der Bau-Reihenfolge).

---

## 6. Frontend — Wizard & Ergebnis-Ansicht

### 6.1 Item-Rendering: intake vs. Legacy

`ItemRow.tsx` bekommt eine Verzweigung: hat das Item `item.intake` (≠ null) → **`IntakeBlock`**
rendern; sonst der heutige `StatusSelector` (unverändert → Rückwärtskompatibilität sichtbar im UI).

```tsx
// components/readiness/IntakeBlock.tsx  (neu, Skizze)
//  - rendert je question_key einen Fragenblock mit prompt + help
//  - input_kind:
//      single  → Radiogruppe fragenspezifischer Optionen (option.label)
//      multi   → Checkbox-Gruppe
//      scale   → segmentierte Skala (geordnete Optionen)
//      freetext_struct → Textarea + optionale Struktur-Häkchen
//  - KEINE Ampel-Farben an den Optionen (Optionen sind neutrale Tatsachen!);
//    das abgeleitete Signal erscheint dezent als Bereitschafts-Hinweis, nicht
//    als Bewertung der Wahl ("Versager"-Vermeidung, Design-Regel 2).
//  - prefill: Optionen mit Herkunftshinweis vorbelegen ("aus Mitarbeiterstamm —
//    bitte bestätigen"); Nutzer kann überschreiben.
//  - nach Auswahl: PUT .../intake/{question_id}; bei Optionen mit
//    action=dokument:<template_id> erscheint dezent der bestehende
//    ItemTemplateActions-Button ("Vorlage erzeugen").
```

Die Optik (neutral, ermutigend) folgt dem heutigen freundlichen Ton der Seite („Ganz entspannt
– das ist Ihre Vorbereitung"). Wichtig: Optionen werden **nicht** rot/gelb/grün eingefärbt; die
Farbe entsteht erst in der aggregierten Bereitschaft, nie an der einzelnen Tatsachen-Auswahl.

### 6.2 Maßnahmenplan-/Ergebnis-Ansicht

Die heutige `…/luecken`-Seite (GapList) wird zur **Maßnahmenplan-Ansicht** umgebaut (oder neu
unter `…/plan`), die `GET …/plan` konsumiert:

- **„Das haben Sie schon" (Stärken):** Items mit Signal `stark`/`belegt`, mit Beleg-Referenz
  (Dokument/Event). Grün, motivierend.
- **„Das richten wir gemeinsam ein" (To-dos):** je To-do eine Karte mit Titel, „warum"
  (Begründung aus der Engine), und **Ein-Klick-Aktion**:
  - `dokument:<template_id>` → bestehender Generierungs-Button (`ItemTemplateActions`/
    `GapTemplateActions` wiederverwenden),
  - `prozess:<text>` → Kurzanleitung/Verfahrenshinweis,
  - `nachweis:<was>` → Upload-/Mappe-Hinweis (verlinkt in die Mappe).
- **Kein „Note: C".** Header zeigt Bereitschaftsgrad + Ampel als „Bereitschaft", mit Disclaimer
  wie heute. Der QB-Fortschrittskreis wird zum Bereitschafts-/Bearbeitungsindikator.

### 6.3 Typen (`lib/types.ts`)

Additiv: `IntakeQuestion`, `IntakeOption`, `IntakeAction`, `IntakeResponse`, `ReadinessResult`,
`ActionPlan`/`Todo`/`Strength`. Bestehende Typen (`AnswerStatus`, `CatalogItem`, `Bewertungstyp`)
bleiben für den Legacy-Pfad.

---

## 7. Alembic-Migrationsplan & Seed-Strategie

Aktueller Head: **`0016`** (`0016_org_leistungsflags`). Stil im Repo: numerisch fortlaufend,
**additiv**, sqlite-bewusste CHECK-Behandlung (`if bind.dialect.name != "sqlite"`),
`server_default` für NOT-NULL-Spalten, `models.__init__` registriert alle Tabellen am
`Base.metadata` (env importiert `app.models`). Jede neue Tabelle braucht ihren Import in
`app/models/__init__.py`.

### 7.1 Revisionsreihenfolge (jede additiv, einzeln deploybar)

| Rev | Inhalt | Abhängigkeit |
|---|---|---|
| **0017** | `intake_questions`, `intake_options`, `intake_option_actions` (Katalog-Tabellen, global). CHECK auf `signal`/`action_kind`/`input_kind`. | 0016 |
| **0018** | `intake_responses` (tenant-scoped) + Indizes + UNIQUE(assessment_id, question_id). | 0017 |
| **0019** | `org_facts` (key/value, UNIQUE(org_id, fact_key)) + CHECK auf `source`/`confidence`. | 0016 |
| **0020** | *(optional)* `readiness_answer_evidence` um `intake_response_id` (nullable FK) erweitern, damit Evidence auch an intake-Antworten hängt; oder separate `intake_response_evidence`-Tabelle. Entscheidung in Bau-AP 6. | 0018 |

Jede Revision hat `upgrade()/downgrade()`; CHECK-Constraints werden wie in `0010` nur auf
Nicht-SQLite gesetzt (lokale Tests laufen auf SQLite via `create_all`-Modell-CHECKs). Keine
Daten-Migration nötig (additiv) — Alt-Assessments tragen keine intake_responses und rendern
Legacy.

### 7.2 Keine Datenmigration der Antworten

Bestehende `readiness_answers` werden **nicht** nach `intake_responses` übertragen. Migration
erfolgt **inhaltlich pro Item** (Seed des intake-Schemas), nicht datenseitig. Ein Item ist
„migriert", sobald sein intake-Schema geseedet ist; Antworten darauf entstehen organisch ab dann.

### 7.3 Seed-Strategie für intake-Inhalte (YAML-Erweiterung)

Der bestehende `seed_checklists.py` lädt Katalog-YAML idempotent (skip bei vorhandener
`(pruefteil, version)`). Die intake-Inhalte werden **im selben YAML je Item** ergänzt (kein
zweiter Speicherort → eine Wahrheit):

```yaml
# qpr_2026_teil_1a_2026_2.yaml  (Erweiterung je item, additiv & optional)
- item_code: "QB1.2.1"
  text: "Wird das Sturzrisiko systematisch erfasst und bewertet?"
  help_text: "…"
  evidence_hint: "…"
  intake:                          # NEU — fehlt das Feld, bleibt das Item Legacy
    - question_key: "risiko_erfassung"
      prompt: "Wie halten Sie Risiken (Sturz, Dekubitus, Ernährung …) fest?"
      input_kind: "single"
      fact_key: "praxis.risikoerfassung"
      options:
        - {option_key: "standardformular", label: "Mit standardisiertem Risiko-Assessment-Formular",
           signal: "stark", actions: [{kind: nachweis, target: "Assessment-Bogen in die Mappe"}]}
        - {option_key: "formlos", label: "Formlos im Pflegebericht notiert",
           signal: "teil", actions: [{kind: dokument, target: "risikoassessment_bogen"}]}
        - {option_key: "muendlich", label: "Nur mündlich im Team",
           signal: "offen", actions: [{kind: dokument, target: "risikoassessment_bogen"},
                                       {kind: prozess, target: "Verfahrensregel zur Risikoerfassung"}]}
        - {option_key: "keins", label: "Noch kein festes Vorgehen",
           signal: "offen", actions: [{kind: dokument, target: "risikoassessment_bogen"}]}
    - question_key: "risiko_intervall"
      prompt: "In welchen Abständen wiederholen Sie die Einschätzung?"
      input_kind: "scale"
      options:
        - {option_key: "bei_veraenderung", label: "Bei jeder Veränderung", signal: "stark"}
        - {option_key: "feste_intervalle", label: "In festen Intervallen", signal: "stark"}
        - {option_key: "anlasslos", label: "Nur anlasslos", signal: "teil"}
        - {option_key: "nicht_festgelegt", label: "Nicht festgelegt", signal: "offen",
           actions: [{kind: prozess, target: "Wiederholungs-Intervall festlegen"}]}
```

`seed_checklists._seed_file` wird erweitert: liest `item_data.get("intake")`, schreibt
`intake_questions`/`intake_options`/`intake_option_actions`. **Idempotenz:** beim erneuten Seed
einer bereits existierenden Version werden intake-Inhalte des Items **upsert**-artig
abgeglichen (Schema-Inhalte dürfen sich innerhalb einer Katalogversion verfeinern, ohne neue
Version) — Entscheidung: für 2026.2 (in Arbeit) ist Upsert ok; für eingefrorene Versionen
besser neue Katalogversion. **Seed-Validierung:** `actions.target` mit `kind=dokument` wird gegen
`document_generator.REGISTRY`-IDs geprüft (Seed bricht bei unbekannter Template-ID ab → keine
toten Vorlagen-Links). Die QB-Spuren (`qb1.md`…`qb5.md`) liefern die `intake`-Blöcke je Item;
die Architektur-Spur liefert nur das Schema.

### 7.4 Rules/Edges-Seed

`EDGES`/`INFERENCE_RULES` sind Code-Registry (kein Seed). Falls §3.2-Option „Tabelle" gewählt
wird, materialisiert ein idempotenter `seed_rules.py` die Kanten read-only.

---

## 8. Bau-Reihenfolge / Arbeitspakete

> Phasenbezug zu Konzept §5: AP1–AP3 = Phase 1 (Engine/Schema), AP4 = Phase 2 (QB1-Referenz),
> AP5 = Phase 3 (Rollout), AP6 = Phase 4 (Vernetzung scharf), AP7 = Phase 5 (Output-Redesign).
> Aufwand grob in Personentagen (PT), Architektur-/Backend-lastig.

| AP | Inhalt | Abhängig von | Aufwand | Risiko |
|---|---|---|---|---|
| **AP1 — Schema & Modelle** | Models `IntakeQuestion/Option/OptionAction/Response`, `OrgFact`; `__init__`-Registrierung; Migrationen 0017–0019; Pydantic-Schemas (additiv). | — | 3–4 PT | niedrig (additiv) |
| **AP2 — Fakten-Service** | `facts_service` (`get_facts`/`set_fact`/`facts_from_intake`), `Facts`-Hülle, Leistungs-Katalog (§2.5, Option B) + Spiegelung offers_aki/phkp; `GET /api/org/facts`. | AP1 | 3–4 PT | mittel (Quellen korrekt projizieren) |
| **AP3 — Regel-/Ableitungs-Engine** | `rules/edges.py` + `rules/inference.py` + `rules_engine.evaluate`; `readiness_engine.derive`/`build_action_plan`; Migration `staff_qualification_check` & AKI/pHKP-Filter in Regeln; Unit-Tests (reine Funktionen, wie `compute_scores`-Tests heute). | AP1, AP2 | 5–7 PT | mittel-hoch (Kernlogik, Konfliktlösung, Transparenz) |
| **AP4 — QB1 Referenz end-to-end** | QB1/1a-intake-YAML (aus `qb1.md`), Seed-Loader-Erweiterung + Validierung; Katalog-API liefert `intake`; `IntakeBlock.tsx` (single/multi/scale); `PUT …/intake/{qid}`; `…/plan`-Endpoint + Maßnahmenplan-Ansicht für QB1; Persona-Test (Querschnitt-Kriterium). | AP1–AP3 | 6–8 PT | mittel (erste UI/Inhalt-Integration) |
| **AP5 — Rollout alle QB** | intake-YAML QB2–QB5 (1a) + QB1/2/4/5 (1b) aus den QB-Spuren; freetext_struct für QB4/QB2; Frage↔Frage- & Leistungs-Relevanz-Regeln scharf; `prefill` aus Facts. | AP4 | 8–12 PT (inhaltslastig, parallelisierbar je QB) | mittel (fachliche Korrektheit je Item) |
| **AP6 — Vernetzung scharf** | Mitarbeiter→Quali-prefill, Ereignis→Item-Nachweis-Regeln, Dokument→„belegt"-Rückkopplung (Migration 0020 / Evidence an intake), Stammdaten→Doku-Köpfe via gemeinsame `Facts`. | AP3, AP5 | 4–6 PT | mittel |
| **AP7 — Output-Redesign** | Report-PDF (`readiness_pdf.py`) + Dashboard von „Note" auf „Stärken + Maßnahmenplan mit Ein-Klick-Vorlagen"; alte `qb_scores`/`overall_score`-Felder deprecaten. | AP4–AP6 | 4–6 PT | niedrig-mittel |

**Kritischer Pfad:** AP1 → AP2 → AP3 → AP4. AP5 ist nach AP4 stark parallelisierbar (ein QB je
Inhalts-Agent, gegen dasselbe Schema/dieselbe Engine). AP6/AP7 setzen auf den fertigen Datenfluss.

### 8.1 Risiken & Gegenmaßnahmen

- **Doppelte Wahrheit (intake_responses ⟷ readiness_answers in einem Assessment).** Klare
  Regel: pro Item entscheidet die Existenz eines intake-Schemas, welche Tabelle gilt; die Engine
  normalisiert beide auf ein Signal. Tests, die ein gemischtes Assessment abdecken.
- **Inkonsistente abgeleitete Fakten.** Nichts Abgeleitetes wird als Wahrheit persistiert
  (`org_facts.confidence='abgeleitet'`, explizit gewinnt); Ableitung pull-basiert beim Read →
  keine Stale-Caches.
- **Tote Vorlagen-Links** in intake-Aktionen. Seed-Validierung gegen `REGISTRY` (Build bricht ab).
- **Fachliche Fehlwertung der Signale.** Signal-Zuordnung ist Inhalt der QB-Spuren + Experten-
  Review (Design-Regel 6); Architektur stellt nur sicher, dass jede Aussage eine Begründung führt
  (überprüfbar im Report).
- **Rückwärtskompatibilität der API.** Ausschließlich additive Felder; `/gaps` & `qb_scores`
  bleiben bis AP7 befüllt; Alt-Frontend/Alt-Report laufen während des gesamten Rollouts weiter.
- **SQLite-Tests vs. Postgres-Prod.** CHECK-Constraints sqlite-bewusst (wie `0010`/Modell-CHECKs);
  JSON-Spalten sind in beiden ok (`sqlalchemy.types.JSON`, wie `staff_members.functions`).

### 8.2 Rückwärtskompatibilitäts-Strategie (zusammengefasst)

1. Neue Tabellen *neben* alten — keine Drops, keine Spalten-Umdeutung.
2. Item ohne intake-Schema → exakt heutiges Rendering/Scoring (Fallback im Frontend + Engine).
3. API nur additiv erweitern; Legacy-Endpoints/-Felder als Alias/deprecated behalten.
4. Inhaltliche Migration QB für QB; jederzeit teil-migrierter Zustand lauffähig (gemischtes
   Assessment unterstützt).
5. Generierung/Mappe/Evidence/Slots bleiben Bestand und werden nur angekoppelt.

---

## Zusammenfassung (8 Zeilen)

1. Drei neue Katalog-Tabellen (`intake_questions/options/option_actions`) tragen fragenspezifische
   Optionen mit `signal` ∈ {stark,teil,offen,nz} + `aktionen[]` (dokument/prozess/nachweis); eine
   tenant-Tabelle `intake_responses` hält die Antworten — additiv neben `checklist_items`/`readiness_answers`.
2. Items ohne intake-Schema bleiben Legacy (heutiges Rendering & Scoring) → echte Rückwärtskompatibilität.
3. Profil-Speicher „facts": Primärtabellen bleiben Quelle, ein `facts_service` assembliert eine
   einheitliche `Facts`-Sicht, `org_facts` (key/value) beheimatet heimatlose & inferierte Fakten.
4. Verknüpfungs-/Regelschicht als deklarative Code-Registry (`EDGES` + `INFERENCE_RULES`); die
   hartcodierte Qualifikations-Logik und der AKI/pHKP-Filter werden hierhin generalisiert.
5. Ableitungs-Engine `readiness_engine.derive()` (reine Funktion, Nachfolger von `compute_scores`)
   berechnet Item-Signal, Relevanz, „belegt", QB-Bereitschaft und einen handlungsorientierten Maßnahmenplan.
6. API erweitert sich rein additiv: Katalog mit `intake`+`prefill`, `PUT …/intake/{qid}`,
   `…/plan`; Generierung (`/api/generator/generate`) und Evidence-Kreis bleiben unverändert nutzbar.
7. Frontend: `IntakeBlock` rendert neutrale, fragenspezifische Optionen (keine Ampel an der Wahl);
   Ergebnis-Ansicht zeigt „Stärken + To-dos mit Ein-Klick-Vorlagen" statt einer Note.
8. Migrationen 0017–0020 (additiv, sqlite-bewusst), intake-Inhalte als YAML-Erweiterung je Item
   mit Seed-Validierung gegen die Vorlagen-Registry; Bau in 7 Arbeitspaketen (AP1–AP3 Engine,
   AP4 QB1-Referenz, AP5 Rollout, AP6 Vernetzung, AP7 Output).
