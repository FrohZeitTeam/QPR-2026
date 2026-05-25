# PROJEKT P1 — facts-Schicht & Schema

> Umsetzungsreife Spezifikation. Fundament des R1-Daten-Moats: EINE Eingabe wird als
> Fakt gespeichert und propagiert überallhin (Frage-Vorbefüllung, Dokument-Köpfe,
> Nachweise, Item-Status). Verbindlicher Rahmen: `docs/redesign-plan/01-architektur.md`
> §0–§4/§7, `docs/redesign-plan/10-master-synthese.md` §2, `docs/qpr-readiness-redesign-konzept.md`
> §6a. Stand: 2026-05-25.

---

## 1. Mappt auf (AP/R)

- **Redesign-Roadmap:** `10-master-synthese.md` §6 **AP1 (Schema & Modelle)** + **AP2 (Fakten-Service)** — P1 zieht beide zur „facts-Schicht & Schema"-Einheit zusammen.
- **Architektur:** `01-architektur.md` §1 (intake-Schema), §2 (Profil-Speicher „facts"), §7 (Migrationsplan).
- **Forschungsrichtung:** **R1** („vernetzter Daten-Graph Fakt→Frage→Dokument→Nachweis→Status"), Priorität „1 jetzt" (`_konzept.md`).
- **Vision:** `qpr-readiness-redesign-konzept.md` §6a („Geben Sie Ihre Realität EINMAL ein → das System hält sie konsistent").

**Wichtige Ist-Stand-Feststellung (verifiziert im Code):** Das Schema-Fundament existiert
bereits teilweise. Migration **0017** (`0017_intake_schema.py`) hat `intake_questions`,
`intake_options`, `intake_option_actions`, `intake_responses` und `org_facts` angelegt; die
Modelle liegen in `app/models/intake.py` und sind in `app/models/__init__.py` registriert.
`app/services/facts_service.py` enthält bereits `build_facts()`, `set_fact()` und die
Projektionen `_project_org/_staff/_intake` + `_apply_org_facts`. **Aktueller Migrations-Head
ist 0018** (`0018_user_org_memberships`), nächste freie Nummer ist **0019**.
P1 ist daher überwiegend **Erweiterung + Vervollständigung**, nicht Neubau: es schließt den
Propagations-Pfad, der heute fehlt (Provenienz, `facts_from_intake`, Vorbefüllung/`prefill`,
`doc.*`/`event.*`/`leistung.*`-Projektion, Fakten-API).

---

## 2. Ziel & Nutzen

**Ziel:** Eine kohärente facts-Schicht, in der jede vom Dienst erfasste Tatsache **genau einmal**
lebt und über eine einheitliche, deterministische Lese-Sicht (`Facts`) überallhin propagiert:

1. **Lese-Assemblierung** — `build_facts(db, org_id)` projiziert alle Quellen (Stammdaten,
   Leistungsspektrum, Personal, intake-Antworten, generische `org_facts`) auf flache `fact_key`s in
   EIN `Facts`-Objekt. Diese Sicht ist die **einzige** Datenquelle für die Regel-/Ableitungs-Engine
   (P2) und den Dokument-Generator → Doku-Köpfe und Bereitschaft stammen garantiert aus derselben
   Wahrheit.
2. **Schreib-Propagation** — eine intake-Antwort wird über `intake_questions.fact_key` automatisch
   zum Fakt (`facts_from_intake`); Stammdaten-/Personal-Änderungen sind durch Projektion sofort
   sichtbar; abgeleitete Fakten (von P2) landen idempotent über `set_fact(confidence='abgeleitet')`.
3. **Provenienz** — jeder Fakt kennt seine Herkunft (`source`, `confidence`, `source_ref_id`,
   `reason`), damit jede abgeleitete Aussage später mit „weil …" erklärbar ist (Transparenz,
   Architektur §3.3 / Design-Regel 1).
4. **Vorbefüllung** — `Facts` + Regeln liefern je intake-Frage ein `prefill` (z. B.
   Qualifikationsfragen aus dem Personalstamm), das der Nutzer nur bestätigt → „einmal erfassen".

**Nutzen:** Beseitigt Doppeleingaben, macht Konsistenz strukturell garantiert (nichts Abgeleitetes
wird als Wahrheit dupliziert), und ist die Voraussetzung dafür, dass P2 (Regel-Registry/`derive()`)
und alle nachgelagerten Projekte gegen **einen** Lookup statt verstreuter Tabellen laufen.

---

## 3. Abhängigkeiten

| Richtung | Projekt | Art |
|---|---|---|
| **Voraussetzung für P1** | — | P1 ist das Fundament, hat keine P-Projekt-Vorbedingung. Setzt nur den bestehenden Bestand voraus (Modelle `Organization`, `StaffMember`, `ChecklistItem`, `ReadinessAssessment`, `IntakeQuestion/Response`, `OrgFact`, `Document`, `Event` — alle vorhanden) und Migration 0017/0018 (vorhanden). |
| **P1 ist Voraussetzung für** | **P2** (Regel-Registry & `derive()`) | P2 liest ausschließlich über `build_facts()`/`Facts` und schreibt abgeleitete Fakten nur über `set_fact`/`apply_derived_facts`. Schnittstelle in §6 fixiert (mit p2-engine abgestimmt). |
| | **P3+** (Vorbefüllung-/Maßnahmenplan-/Output-Projekte) | konsumieren `Facts` + `GET /api/org/facts` + `prefill`. |

Innerhalb P1 gilt die Reihenfolge: Migration/Modelle (§4) → Service-Erweiterung (§6) → API (§5) → UI-Hooks (§7).

---

## 4. Datenmodell & Migrationen

**Leitlinie:** rein **additiv & rückwärtskompatibel** (Architektur §0.1, §8.2). Keine Bestandsspalte
wird umgedeutet oder gedropt. CHECK-Constraints SQLite-bewusst (`if bind.dialect.name != "sqlite"`,
Stil wie `0010`), `server_default` für NOT-NULL-Spalten.

### 4.1 Bestand (vorhanden, NICHT neu — Referenz)

Tabellen aus Migration 0017 (`app/models/intake.py`), unverändert wiederverwendet:

- `intake_questions(id, item_id→checklist_items, question_key str32, prompt text, help_text text?, input_kind str16∈{single,multi,scale,freetext_struct}, sort_order int, fact_key str64?, required bool)` — UNIQUE(item_id, question_key).
- `intake_options(id, question_id→intake_questions, option_key str40, label text, signal str8∈{stark,teil,offen,nz}, sort_order int, is_default_nz bool, helptext text?)` — UNIQUE(question_id, option_key).
- `intake_option_actions(id, option_id→intake_options, action_kind str12∈{dokument,prozess,nachweis}, target str120, sort_order int)`.
- `intake_responses(id, org_id, assessment_id, question_id, selected_option_ids JSON, scale_value int?, freetext text?, derived_signal str8?, answered_by_user_id?, answered_at?, created_at, updated_at)` — UNIQUE(assessment_id, question_id).
- `org_facts(id, org_id→organizations CASCADE, fact_key str64, value_json JSON, source str16∈{intake,stammdaten,staff,event,doc,manuell,inferiert}, source_ref_id int?, confidence str8∈{explizit,abgeleitet}, valid_at, created_at, updated_at)` — UNIQUE(org_id, fact_key), index(org_id).

### 4.2 NEU — Migration `0019_org_fact_provenance.py` (Revises: 0018)

Erweitert `org_facts` um ein Provenienz-/Begründungsfeld und einen Lookup-Index. Das ist die
einzige Schemaänderung von P1 (alles andere ist Service-Logik gegen Bestandstabellen).

| Spalte | Typ | Null | Default | Zweck |
|---|---|---|---|---|
| `reason` | `String(300)` | ja | NULL | menschenlesbare Begründung der Fakt-Herkunft (Transparenz §3.3). Bei intake: z. B. „aus Frage QB5.3.1". Bei abgeleiteten Fakten: die Regel-`reason`. |
| `superseded_by_id` | `Integer` | ja | NULL | optionaler Selbst-Verweis auf den nachfolgenden Fakt-Stand (leichtgewichtige Historie ohne eigene Tabelle; UNIQUE(org_id,fact_key) bleibt → nur der aktuelle Fakt ist „live", abgelöste werden NICHT in derselben Tabelle gehalten — dieses Feld ist Vorbereitung für eine spätere History-Tabelle und bleibt in P1 stets NULL). |

```python
def upgrade() -> None:
    op.add_column('org_facts', sa.Column('reason', sa.String(length=300), nullable=True))
    op.add_column('org_facts', sa.Column('superseded_by_id', sa.Integer(), nullable=True))
    # Lese-Pfad der Engine: gezielter Lookup je (org_id, fact_key-Präfix).
    op.create_index('ix_org_facts_org_factkey', 'org_facts', ['org_id', 'fact_key'])

def downgrade() -> None:
    op.drop_index('ix_org_facts_org_factkey', table_name='org_facts')
    op.drop_column('org_facts', 'superseded_by_id')
    op.drop_column('org_facts', 'reason')
```

Modell-Ergänzung in `app/models/intake.py` (additiv, an `class OrgFact`):

```python
    reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    superseded_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
```

> **Bewusste Entscheidung gegen eine separate `org_fact_history`-Tabelle in P1:** Architektur §3.4
> stellt fest, dass nichts Abgeleitetes als Wahrheit persistiert wird und die Ableitung pull-basiert
> beim Read läuft → es gibt keine Stale-Caches und keinen zwingenden Audit-Bedarf an einer
> Fakt-Historie für das MVP. `reason` (Begründung) + `valid_at` (Zeitpunkt) decken den Transparenz-
> Bedarf. Volle Historie ist **Out-of-scope** (§13) und durch `superseded_by_id` vorbereitet.

### 4.3 fact_key-Namensraum (verbindlich, von P2-Registry referenziert)

| Präfix | Quelle | Beispiele | value-Typ |
|---|---|---|---|
| `org.*` | `organizations`-Spalten (Map in §6) | `org.name`, `org.ik`, `org.pflegesoftware`, `org.leitung_name` | str/null |
| `leistung.*` | `offers_aki/offers_phkp` (gespiegelt) + `org_facts` | `leistung.aki`, `leistung.phkp`, `leistung.behandlungspflege` | bool |
| `staff.*` | `staff_members` (aktiv, nicht gelöscht) | `staff.members` (list[dict], **strukturierter Durchstich** — siehe unten), `staff.count` (int), `staff.functions` (list), `staff.qualifications` (list) | list/int |
| `intake.<fact_key>` | `intake_responses` über `intake_questions.fact_key` | `intake.risikoerfassung` | dict (Antwort-Projektion) |
| `doc.*` | `documents` (freigegeben) | `doc.released_slots` (list slot_key), `doc.released_templates` (list bound_template_id) | list |
| `event.*` | `events` | `event.count` (int), `event.by_qb` (dict QBx→count) | int/dict |
| `leitlinie.*` | `org_facts` (Auswahl persistiert) | `leitlinie.QB1.2.1` | dict |

Werte sind stets JSON-serialisierbar (bool/str/num/list/dict). Der Namensraum ist stabil — P2-Regeln
und Doku-Generator referenzieren genau diese Keys.

**`staff.members` — strukturierter Durchstich (Fachlogik bleibt in der Regelschicht):** P1
projiziert die Mitarbeitenden als rohe, strukturierte Liste; es bewertet **keine** fachlichen
Schwellwerte (§71/§53b-UE-Stunden, 8-Jahres-Rahmenfrist). Diese Schwellwertlogik gehört in die
P2-Regel (`staff_quali`-Referenzregel), nicht in die facts-Schicht (Architektur §0.3: „Deklarativ
vor imperativ"; facts = Projektion, keine if-Kaskaden). Form je Eintrag (aus `StaffMember`,
nur aktiv & `deleted_at IS NULL`):
```python
{
  "id": int, "functions": list[str],          # Teilmenge von STAFF_FUNCTIONS
  "primary_qualification": str | None,
  "qualification_date": "YYYY-MM-DD" | None,
  "weiterbildung_ue": int | None,             # UE-Stunden (Regel prüft >=460 / >=160/173)
  "additional_qualifications": list[dict],    # [{"title","year"?,"expiry"?}]
  "training_history": list[dict],             # [{"theme","date","hours"?}]
  "employment_date": "YYYY-MM-DD" | None,     # Regel rechnet 8-J.-Rahmenfrist selbst
}
```
`staff.count`/`staff.functions`/`staff.qualifications` bleiben als vor-aggregierte Bequemlichkeits-
Fakten erhalten (additiv, für einfache `.get()`-Prädikate und Anzeige) — sie sind reine Ableitungen
aus `staff.members`, keine Fachbewertung.

---

## 5. API / Endpunkte

Konvention bleibt `/api/...`, org-scoped, Pydantic-Schemas, `public_token`-Auflösung. Alle
Erweiterungen sind **additiv** (bestehende Felder/Endpoints brechen nicht).

### 5.1 NEU — `GET /api/org/facts`

Read-only-Sicht der assemblierten `Facts` (Architektur §5.4) für „auto-befüllt aus
Stammdaten/Mitarbeiter"-Anzeige.

- **Request:** keine Body-Parameter; org aus Auth-Kontext. Optional Query `?prefix=staff.` filtert auf einen Namensraum.
- **Response 200:**
  ```json
  {
    "org_id": 42,
    "facts": [
      {"fact_key": "org.name", "value": "Pflegedienst Muster", "source": "stammdaten",
       "confidence": "explizit", "reason": null, "valid_at": "2026-05-20T10:00:00Z"},
      {"fact_key": "staff.functions", "value": ["leitung","pflegefachkraft"],
       "source": "staff", "confidence": "explizit", "reason": null, "valid_at": "..."}
    ]
  }
  ```
- Sensible Felder (Billing/Stripe, Kontakt-PII über das Nötige hinaus) werden **gefiltert** (Allowlist im Service, §6).

### 5.2 NEU — `PUT /api/org/facts/{fact_key}`

Expliziter Nutzer-Override eines Fakts (für „heimatlose" Profil-Merkmale, die kein eigenes
Stammdaten-Feld haben, z. B. `leistung.medikamentengabe`).

- **Request Body:** `{ "value": <json>, "reason": "<optional>" }`
- **Verhalten:** ruft `set_fact(..., source="manuell", confidence="explizit")`. Explizit gewinnt gegen jeden abgeleiteten Wert.
- **Response 200:** der gespeicherte Fakt (Struktur wie §5.1-Element). **422** bei nicht erlaubtem `fact_key` (Allowlist) oder nicht-JSON-serialisierbarem Wert.

### 5.3 ERWEITERT — `GET /api/catalog/active` liefert `prefill` je intake-Frage

Additives Feld je intake-Frage (Architektur §5.4):
`prefill: { option_keys?: string[], value?: <json>, source: string, reason: string } | null`.
Berechnet aus `Facts` + Vorbefüllungs-Regeln (§6.5). Frontend zeigt Vorbelegung mit
Herkunftshinweis und lässt sie bestätigen/ändern. Items/Fragen ohne ableitbare Vorbefüllung liefern
`prefill: null`. **Keine** Änderung an bestehenden Item-/Options-Feldern.

### 5.4 Hinzu-Trigger (kein eigener Endpoint)

Der bestehende `PUT /api/readiness/assessments/{ref}/intake/{question_id}` (von P-Intake/AP4
gebaut) ruft nach dem Persistieren von `intake_responses` zusätzlich
`facts_service.facts_from_intake(db, org_id, assessment_id)` (§6.4). P1 stellt die Funktion bereit;
die Verdrahtung im Endpoint ist eine Ein-Zeilen-Ergänzung und gehört zur P1-Akzeptanz (§9).

---

## 6. Services / Kernlogik

Datei: `app/services/facts_service.py` (**erweitern**, nicht ersetzen — der Bestand aus §1 bleibt).

### 6.1 `Facts`-Hülle (additiv erweitert)

```python
@dataclass
class FactProvenance:
    source: str                 # intake|stammdaten|staff|event|doc|manuell|inferiert
    confidence: str             # explizit|abgeleitet
    source_ref_id: int | None
    reason: str | None
    valid_at: datetime | None

@dataclass
class Facts:
    org_id: int
    values: dict[str, Any] = field(default_factory=dict)
    _provenance: dict[str, FactProvenance] = field(default_factory=dict)  # NEU

    def get(self, key: str, default: Any = None) -> Any: ...
    def has(self, key: str) -> bool: ...
    def provenance(self, key: str) -> FactProvenance | None:        # NEU
        return self._provenance.get(key)
    def match(self, glob: str) -> dict[str, Any]:                    # NEU (P2-Wunsch)
        """Alle (key,value) deren key dem Glob (Präfix mit '*') entspricht."""
    # Bestehende Bequemlichkeits-Properties/Helfer bleiben:
    #   org_name, ik, pflegesoftware, offers_aki, offers_phkp, staff_count
    def staff_with_function(self, function: str) -> bool: ...        # EXISTIERT (bool!)
    # NEU für P2-Regel-Prädikate (doc_belegt / event_nachweis):
    def has_document(self, *, slot_key: str | None = None,           # NEU
                     template_id: str | None = None,
                     released: bool = True) -> bool:
        """True, wenn ein (freigegebenes) Dokument mit slot_key bzw. bound_template_id
        existiert. Gespeist aus doc.released_slots / doc.released_templates (§6.2)."""
    def events(self, *, qb: str | None = None) -> list[dict]:        # NEU
        """Ereignisse der Org, optional auf einen QB gefiltert. KEIN item_code-Filter:
        `events` trägt nur qb_key, kein item_code (im Modell verifiziert) →
        item_code-Granularität ist Out-of-scope (§13)."""
```

Die Provenienz wird bei jeder Projektion mitgeschrieben (z. B. `org.*` → `source="stammdaten"`,
`staff.*` → `source="staff"`, `org_facts` → die gespeicherte `source`/`confidence`/`reason`).

### 6.2 Lese-Assemblierung (Bestand erweitert)

```python
def build_facts(db: Session, org_id: int) -> Facts:
    """Assembliert die vollständige Org-Wahrheit aus ALLEN Quellen in EIN Facts.
    Rein lesend, deterministisch. Reihenfolge (spätere füllt nur Lücken außer
    org_facts-explizit, siehe Konfliktregel §6.6):
        _project_org → _project_leistung → _project_staff
        → _project_documents → _project_events → _project_intake → _apply_org_facts
    """
```

NEUE/erweiterte Projektionen (ergänzen die bestehenden `_project_org/_staff/_intake`/`_apply_org_facts`):

```python
def _project_staff(db, org_id, facts) -> None:
    """ERWEITERT: schreibt zusätzlich staff.members (list[dict], strukturierter Durchstich,
    §4.3) neben den bestehenden staff.count/functions/qualifications. KEINE Schwellwert-
    Bewertung hier (UE-Stunden/Rahmenfrist) — das macht die P2-staff_quali-Regel."""

def _project_leistung(org, db, org_id, facts) -> None:
    """leistung.aki/leistung.phkp aus offers_aki/offers_phkp spiegeln (Rückwärtskompat.,
    Architektur §2.5); weitere leistung.* kommen aus org_facts (in _apply_org_facts)."""

def _project_documents(db, org_id, facts) -> None:
    """doc.released_slots (list slot_key) + doc.released_templates (list bound_template_id)
    aus documents mit released_at IS NOT NULL und deleted_at IS NULL. Speist 'belegt' (P2)."""

def _project_events(db, org_id, facts) -> None:
    """event.count (int) + event.by_qb (dict QBx->count) aus events der Org. Lebende Nachweise."""
```

### 6.3 Schreibhelfer (Bestand, um `reason` erweitert)

```python
def set_fact(db, org_id, fact_key, value, *, source, source_ref_id=None,
             confidence="explizit", reason=None) -> OrgFact:
    """Upsert in org_facts (UNIQUE(org_id,fact_key)). Konfliktregel: ein vorhandener
    expliziter Fakt wird von einem abgeleiteten Schreibversuch NICHT überschrieben
    (Nutzer-Override gewinnt). Setzt valid_at=utcnow, persistiert reason. Idempotent
    bei gleichem (value, source, confidence)."""
```

### 6.4 Propagation intake → Fakt

```python
def facts_from_intake(db, org_id, assessment_id) -> list[OrgFact]:
    """Projiziert alle intake_responses des Assessments → org_facts, über
    intake_questions.fact_key (nur Fragen MIT gesetztem fact_key). Schreibt je Antwort
    set_fact(fact_key=f"intake.{q.fact_key}" wenn nicht schon mit 'intake.'-Präfix,
    value=_intake_value(response), source='intake', source_ref_id=response.id,
    confidence='explizit', reason=f"aus Frage {item.item_code}/{q.question_key}").
    Wird nach jedem intake-Antwort-Upsert getriggert (Architektur §3.4). Idempotent."""
```

### 6.5 Vorbefüllung (prefill)

```python
def prefill_for_question(facts: Facts, question: IntakeQuestion) -> dict | None:
    """Liefert eine Vorbelegung {option_keys?|value?, source, reason} aus Facts, falls die
    Frage über ihren fact_key (oder eine Vorbefüllungs-Regel) aus dem Profil ableitbar ist.
    Beispiel: QB5.3-Qualifikationsfrage mit fact_key 'staff.has_qmb' → prefill aus
    facts.staff_with_function('qmb'). Liefert None, wenn nichts ableitbar."""
```

Die konkrete Frage→Fakt-Vorbefüllungs-Zuordnung lebt als kleine deklarative Map (`PREFILL_RULES`),
die P2 später in die Regel-Registry überführen kann; P1 liefert das Gerüst + die Stammdaten-/
Personal-Vorbefüllung als Referenz.

### 6.6 Konfliktregel (Projektions-Präzedenz)

Deterministisch, reihenfolge-stabil (Architektur §2.3):
1. Primärquellen-Projektion (`org.*`, `leistung.*`, `staff.*`, `doc.*`, `event.*`, `intake.*`) füllt `values`.
2. `_apply_org_facts` zuletzt: `confidence='explizit'` **überschreibt** auch eine bereits projizierte Primärquelle (Nutzer-Override); `confidence='abgeleitet'` **füllt nur Lücken** (überschreibt eine Primärquelle NICHT).

### 6.7 Schnittstelle zu P2 (mit p2-engine abgestimmt)

Lesevertrag mit p2-engine abgestimmt (Korrekturen ggü. Architektur-Skizze §2.4 eingearbeitet):

- **Lesequelle (einzig):** `build_facts(db, org_id) -> Facts` — **NICHT** `get_facts` (Skizzen-Name in §2.4; der reale Code heißt `build_facts`). P2 iteriert **nicht** selbst über Primärtabellen.
- **`Facts` ist eine konkrete Dataclass** (typsicher, im Unit-Test mockbar), kein rohes dict; `.values` bleibt öffentlich nur für Debug/Serialisierung.
- **Regel-Prädikate** nutzen: `f.get(key, default)`, `f.has(key)` (für predicate `exists` — nicht `get()!=None`), `f.match(glob)`, `f.staff_with_function(fn) -> bool`, `f.has_document(slot_key=…|template_id=…, released=True) -> bool`, `f.events(qb=None) -> list`, `f.provenance(key) -> FactProvenance` (für Begründungsketten).
- **Leistungsflags:** `f.get("leistung.aki")`/`f.get("leistung.phkp")`/`f.get("leistung.<key>")` als bool, inkl. Spiegelung der Alt-Flags `offers_aki/offers_phkp`.
- **Schreiben abgeleiteter Fakten:** P2-`derive()` bleibt **rein** (schreibt nichts; reine Funktion wie das alte `compute_scores`). Materialisierung ausschließlich separat über:
  ```python
  def apply_derived_facts(db, org_id, derivations) -> list[OrgFact]:
      """Mappt P2-Derivations [{fact_key, value, reason}] auf set_fact(
      source='inferiert', confidence='abgeleitet'). Idempotent; respektiert explizit>abgeleitet."""
  ```
- **Offener Mini-Punkt:** Ob `staff_with_function` als bool genügt oder P2 die Personenliste braucht (dann ergänze ich additiv `staff_members_with_function(fn) -> list`). Default = bool; rein additive Erweiterung, kein Schnittstellenbruch.

---

## 7. Frontend / UI

P1 ist überwiegend Backend. Frontend-Berührung minimal und additiv:

- **Profil-/Wizard-Anzeige:** Vorbelegte intake-Optionen werden mit Herkunftshinweis gerendert
  („aus Mitarbeiterstamm — bitte bestätigen") aus dem neuen `prefill`-Feld der Katalog-API (§5.3).
  Die eigentliche `IntakeBlock`-Komponente baut **AP4/P-Intake**, nicht P1; P1 liefert nur das
  Datenfeld + Typ.
- **Typen (`apps/frontend/.../lib/types.ts`):** additiv `FactView`, `FactProvenance`, `Prefill`.
- Kein neuer Screen, keine Änderung an bestehenden Komponenten.

---

## 8. Wiederverwendung (konkrete bestehende Dateien/Funktionen)

| Wiederverwendet | Datei | Wie |
|---|---|---|
| `build_facts`, `set_fact`, `_project_org/_staff/_intake`, `_apply_org_facts`, `_intake_value`, `Facts`, `_ORG_COLUMN_MAP`, `EXPLIZIT/ABGELEITET` | `app/services/facts_service.py` | Basis; um Provenienz, `_project_leistung/_documents/_events`, `facts_from_intake`, `prefill_for_question`, `apply_derived_facts` erweitern. |
| `OrgFact`, `IntakeQuestion`, `IntakeResponse` | `app/models/intake.py` | `OrgFact` um `reason`/`superseded_by_id` erweitern; Rest unverändert. |
| `Organization` (Spalten), `StaffMember` (functions/qualification), `Document` (`released_at`,`slot_key`,`bound_template_id`), `Event` | `app/models/*.py` | Projektionsquellen. |
| Alembic-Stil (sqlite-bewusste CHECKs, `server_default`, fortlaufende Nummer) | `migrations/versions/0010_*`, `0017_*` | Vorlage für `0019`. |
| Modell-Registrierung | `app/models/__init__.py` | bereits vorhanden; keine neue Tabelle → kein neuer Import nötig. |
| Auth/org-scope/`public_token`-Auflösung | bestehende Router-Dependencies (vgl. `readiness`-Router) | für die zwei neuen `/api/org/facts`-Endpoints. |

---

## 9. Akzeptanzkriterien (Gegeben/Wenn/Dann)

1. **Migration additiv & reversibel.** *Gegeben* eine DB auf Head 0018; *wenn* `alembic upgrade head` läuft; *dann* hat `org_facts` die Spalten `reason`, `superseded_by_id` und den Index `ix_org_facts_org_factkey`, und `alembic downgrade -1` entfernt sie ohne Fehler. Keine andere Tabelle verändert.
2. **Lese-Assemblierung vollständig.** *Gegeben* eine Org mit Stammdaten, 2 aktiven Mitarbeitenden (Funktionen `leitung`,`qmb`), `offers_aki=true`, 1 freigegebenem Dokument, 1 Event; *wenn* `build_facts(db, org_id)`; *dann* enthält `Facts.values` u. a. `org.name`, `staff.count==2`, `staff.functions==["leitung","qmb"]`, `leistung.aki==True`, `doc.released_slots` (len≥1), `event.count==1` — jeweils mit korrekter `provenance().source`.
3. **intake propagiert zum Fakt.** *Gegeben* eine intake-Frage mit `fact_key="risikoerfassung"` und eine beantwortete `intake_response`; *wenn* `facts_from_intake(db, org_id, assessment_id)`; *dann* existiert `org_facts`-Zeile `fact_key="intake.risikoerfassung"`, `source="intake"`, `source_ref_id==response.id`, `confidence="explizit"`, und `build_facts(...).get("intake.risikoerfassung")` liefert die Antwort-Projektion.
4. **Explizit gewinnt gegen abgeleitet.** *Gegeben* ein expliziter Fakt `leistung.medikamentengabe=true`; *wenn* `set_fact(..., confidence="abgeleitet", value=false)`; *dann* bleibt der Wert `true` und die Zeile unverändert.
5. **Abgeleitet füllt nur Lücken.** *Gegeben* `org.pflegesoftware` aus Stammdaten projiziert; *wenn* ein `org_facts`-Eintrag `confidence="abgeleitet"` für denselben Key existiert; *dann* gewinnt die Primärquelle in `build_facts`.
6. **API liefert Sicht & Override.** *Gegeben* Auth als Org-Nutzer; *wenn* `GET /api/org/facts`; *dann* 200 mit gefilterter Fakten-Liste (kein Stripe-/Billing-Feld). *Wenn* `PUT /api/org/facts/leistung.medikamentengabe {value:true}`; *dann* 200 und der Fakt ist `source="manuell"`, `confidence="explizit"`. *Wenn* ein nicht-allowlisteter `fact_key`; *dann* 422.
7. **prefill ableitbar.** *Gegeben* eine Frage mit Personal-bezogenem `fact_key`; *wenn* `GET /api/catalog/active`; *dann* trägt die Frage ein `prefill` mit `source` und `reason`, das zur `Facts`-Sicht passt; Fragen ohne Ableitung liefern `prefill: null`.
8. **Rückwärtskompatibilität.** *Gegeben* der bestehende Test-/Render-Pfad; *wenn* P1 deployt ist; *dann* laufen alle bestehenden readiness-/Legacy-Tests unverändert grün (keine API-Feld-Entfernung, keine Spalten-Umdeutung).
9. **P2-Schnittstelle stabil.** *Gegeben* `build_facts`-Ausgabe; *wenn* P2 `Facts.get/has/match/provenance` nutzt; *dann* deckt eine Vertrags-Testdatei (`test_facts_contract.py`) genau die §6.7-Signatur ab.

---

## 10. Teststrategie

- **Unit (pytest, SQLite, `Base.metadata.create_all`):**
  - `test_build_facts.py` — je Projektion (org/leistung/staff/doc/event/intake/org_facts) ein Test; Konfliktregel §6.6 (explizit überschreibt, abgeleitet füllt nur); Provenienz korrekt.
  - `test_set_fact.py` — Upsert, Idempotenz, explizit>abgeleitet, `reason` persistiert.
  - `test_facts_from_intake.py` — Propagation, Fragen ohne `fact_key` ignoriert, Idempotenz bei Re-Trigger.
  - `test_prefill.py` — Personal-/Stammdaten-Vorbefüllung, None-Fall.
  - `test_facts_contract.py` — friert die P2-Schnittstelle (§6.7) ein.
- **API (TestClient):** `GET/PUT /api/org/facts` inkl. Allowlist-Filter & 422; `GET /api/catalog/active` enthält `prefill`-Feld.
- **Migration:** `alembic upgrade head` + `downgrade -1` gegen SQLite **und** Postgres-CI; Idempotenz-Check.
- **Determinismus:** `build_facts` zweimal aufrufen → identisches `values`-Dict (reine Lesefunktion, kein IO-Seiteneffekt).

---

## 11. Aufwand

**M (mittel) — ca. 4–6 PT.**
- Migration 0019 + Modell-Felder: ~0.5 PT.
- `Facts`-Provenienz + `match()` + neue Projektionen (`leistung/documents/events`): ~1.5 PT.
- `facts_from_intake` + `prefill_for_question` + `apply_derived_facts`: ~1.5 PT.
- API (2 neue Endpoints + Katalog-`prefill`-Feld + Pydantic + Allowlist): ~1 PT.
- Tests (Unit + API + Migration + Contract): ~1–1.5 PT.

Risikoarm, weil weitgehend additive Erweiterung eines bereits existierenden Service/Schemas.

---

## 12. Risiken

| Risiko | Wirkung | Gegenmaßnahme |
|---|---|---|
| Falsche Quellen-Projektion (z. B. inaktive Mitarbeitende mitgezählt) | falsche Fakten → falsche Bereitschaft downstream | bestehende Filter (`is_active`, `deleted_at IS NULL`) konsequent; Unit-Test je Projektion. |
| PII-Leck über `GET /api/org/facts` | Datenschutz | strikte **Allowlist** der ausgelieferten `fact_key`s (Billing/Stripe/interne Felder gefiltert); Test 6. |
| Konfliktregel falsch (abgeleitet überschreibt Primärquelle) | stille Datenverfälschung | deterministische Präzedenz §6.6 + Tests 4/5. |
| `prefill` suggeriert Falsches | Nutzer übernimmt fehlerhafte Vorbelegung | Vorbelegung nur als Vorschlag mit Herkunftshinweis, immer überschreibbar; konservativ (lieber `null` als raten). |
| P1↔P2-Schnittstellen-Drift | P2 baut gegen falsche Annahme | Contract-Test (§10) + laufende Abstimmung mit p2-engine; §6.7 erst nach Rückmeldung finalisieren. |
| SQLite (Test) vs. Postgres (Prod) bei CHECK/JSON | grün lokal, rot in Prod | sqlite-bewusste CHECKs (Stil 0010); Migration in CI gegen beide DBs. |

---

## 13. Out-of-scope

- **Regel-Registry / Inferenz / `derive()`** — gehört zu **P2** (P1 liefert nur Lese-/Schreib-Schnittstelle + `apply_derived_facts`-Andockpunkt).
- **intake-YAML-Inhalte & `IntakeBlock`-UI** — AP4/P-Intake (P1 liefert nur das `prefill`-Datenfeld + Typen).
- **Volle Fakten-Historie / Audit-Trail** (eigene `org_fact_history`-Tabelle, Zeitreisen-Abfragen) — durch `superseded_by_id` vorbereitet, aber nicht gebaut (§4.2-Begründung).
- **Dokument-Generator-Anbindung an `Facts`** (`_build_context` aus `Facts` speisen) — Wiederverwendungs-Hook in §6.2 vorhanden, konkrete Umstellung ist AP6/Output-Projekt.
- **Event→Item-Nachweis-Regeln, Leitlinien-Auswahl-Persistenz scharf** — AP6 (P1 stellt nur die `event.*`/`leitlinie.*`-Projektion bereit).
- **Datenmigration bestehender `readiness_answers` → Fakten** — bewusst keine (Architektur §7.2): Migration erfolgt inhaltlich pro Item via Seed, nicht datenseitig.
- **Person-/fall-scoped facts** (pseudonyme `case_facts` je versorgter Person: `bedarf.*`/`plan.*`/`durchfuehrung.*`/`wirkung.*` für die QPR-2026-Plausibilität am Fall) — bewusst bei **P3 (Fall-/Plausibilität)**. P1-facts bleibt strikt org-scoped (`build_facts(db, org_id)`); `org_facts` wird von P3 NICHT berührt. P3 baut eine eigene additive Ebene, die das P1-Muster spiegelt (Fact-Dataclass + `provenance` + Konfliktregel explizit>abgeleitet) und org-weite Fakten bei Bedarf lesend über `build_facts(...).get(...)` bezieht (kein Duplikat → „ein Fakt = ein Ort" über beide Ebenen). Abgestimmt mit p3-plausibilitaet.
