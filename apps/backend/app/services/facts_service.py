"""facts_service — Profil-Fakten-Speicher (Redesign AP2, §2.1–2.4).

Single Source of Truth als *dünne Lese-Sicht*: Die starken Primärtabellen
(`organizations`, `staff_members`, `intake_responses`) bleiben die Wahrheit;
`build_facts` projiziert sie auf flache `fact_key`s in EIN `Facts`-Objekt, das
Engine und Dokument-Generator gemeinsam konsumieren können.

Projektionsreihenfolge (spätere Quelle überschreibt frühere NUR nach Regel):
    1. ``org.*``        aus organizations (Stammdaten)
    2. ``leistung.*``   aus organizations.offers_aki/offers_phkp (gespiegelt, §2.5)
    3. ``staff.*``      aus staff_members der Org
    4. ``intake.*``     aus intake_responses über intake_questions.fact_key
    5. ``org_facts``    generische key/value zuletzt — Konfliktregel: ein
                        ``confidence='explizit'``-Fakt überschreibt einen
                        bereits abgeleiteten Wert; ein ``abgeleitet``-Fakt füllt
                        nur Lücken (er überschreibt eine Primärquelle NICHT).

Rein lesend (außer `set_fact`). Keine if-Kaskaden über Fakten — nur Projektion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.checklist import ChecklistItem
from app.models.document import Document
from app.models.event import Event
from app.models.intake import IntakeQuestion, IntakeResponse, OrgFact
from app.models.organization import Organization
from app.models.readiness import ReadinessAssessment
from app.models.staff_member import StaffMember

EXPLIZIT = "explizit"
ABGELEITET = "abgeleitet"

# Org-Spalten → fact_key. Schlüssel = fact_key (ohne Präfix-Doppelung), Wert =
# Spaltenname auf dem Organization-Modell. Nur verifizierte Spalten.
_ORG_COLUMN_MAP: dict[str, str] = {
    "org.name": "name",
    "org.pruefteil": "pruefteil",
    "org.ik": "ik_number",
    "org.street": "street",
    "org.postal_code": "postal_code",
    "org.city": "city",
    "org.country": "country",
    "org.contact_email": "contact_email",
    "org.legal_name": "legal_name",
    "org.rechtsform": "rechtsform",
    "org.ust_id": "ust_id",
    "org.register_no": "register_no",
    "org.manager_name": "manager_name",
    "org.dsb_name": "dsb_name",
    "org.dsb_contact": "dsb_contact",
    "org.leitung_name": "leitung_name",
    "org.leitung_qualifikation": "leitung_qualifikation",
    "org.phone": "phone",
    "org.website": "website",
    "org.traeger_name": "traeger_name",
    "org.leitung_mobil": "leitung_mobil",
    "org.stellv_leitung_name": "stellv_leitung_name",
    "org.stellv_leitung_qualifikation": "stellv_leitung_qualifikation",
    "org.hygiene_beauftragter": "hygiene_beauftragter",
    "org.qmb_name": "qmb_name",
    "org.versorgungsgebiet": "versorgungsgebiet",
    "org.leistungsspektrum": "leistungsspektrum",
    "org.pflegesoftware": "pflegesoftware",
}


@dataclass
class FactProvenance:
    """Herkunft eines Fakts (Transparenz §3.3): woher, wie sicher, warum, wann."""

    source: str                  # intake|stammdaten|staff|event|doc|manuell|inferiert
    confidence: str              # explizit|abgeleitet
    source_ref_id: int | None = None
    reason: str | None = None
    valid_at: datetime | None = None


@dataclass
class Facts:
    """Schlanke Hülle über die assemblierte Org-Wahrheit (flache fact_keys)."""

    org_id: int
    values: dict[str, Any] = field(default_factory=dict)
    _provenance: dict[str, FactProvenance] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        """Wert eines fact_key oder ``default``, falls nicht gesetzt."""
        return self.values.get(key, default)

    def has(self, key: str) -> bool:
        """True, wenn der fact_key überhaupt gesetzt (auch mit Wert None) ist."""
        return key in self.values

    def provenance(self, key: str) -> FactProvenance | None:
        """Herkunft eines fact_key (oder None, falls unbekannt)."""
        return self._provenance.get(key)

    def match(self, glob: str) -> dict[str, Any]:
        """Alle (key,value), deren key dem Glob (Präfix mit '*') entspricht.

        Nur ein abschließendes '*' wird als Präfix-Wildcard interpretiert
        (z. B. ``"staff.*"``); ohne '*' exakter Schlüsselvergleich.
        """
        if glob.endswith("*"):
            prefix = glob[:-1]
            return {k: v for k, v in self.values.items() if k.startswith(prefix)}
        return {k: v for k, v in self.values.items() if k == glob}

    # ── Bequemlichkeits-Properties (häufige Lookups) ──────────────────────────
    @property
    def org_name(self) -> Any:
        return self.values.get("org.name")

    @property
    def ik(self) -> Any:
        return self.values.get("org.ik")

    @property
    def pflegesoftware(self) -> Any:
        return self.values.get("org.pflegesoftware")

    @property
    def offers_aki(self) -> bool:
        return bool(self.values.get("leistung.aki"))

    @property
    def offers_phkp(self) -> bool:
        return bool(self.values.get("leistung.phkp"))

    @property
    def staff_count(self) -> int:
        return int(self.values.get("staff.count") or 0)

    def staff_with_function(self, function: str) -> bool:
        """True, wenn ≥1 aktive:r Mitarbeiter:in die gegebene Funktion trägt."""
        return function in (self.values.get("staff.functions") or [])

    def has_document(
        self,
        *,
        slot_key: str | None = None,
        template_id: str | None = None,
        released: bool = True,
    ) -> bool:
        """True, wenn ein (freigegebenes) Dokument mit slot_key bzw. bound_template_id
        existiert. Gespeist aus doc.released_slots / doc.released_templates (§6.2).

        ``released`` ist in P1 stets implizit True (nur freigegebene Dokumente werden
        projiziert); der Parameter friert die P2-Signatur ein.
        """
        if slot_key is not None:
            return slot_key in (self.values.get("doc.released_slots") or [])
        if template_id is not None:
            return template_id in (self.values.get("doc.released_templates") or [])
        return False

    def events(self, *, qb: str | None = None) -> list[dict]:
        """Ereignisse der Org, optional auf einen QB gefiltert.

        KEIN item_code-Filter: ``events`` trägt nur qb_key, kein item_code →
        item_code-Granularität ist Out-of-scope (§13).
        """
        rows: list[dict] = list(self.values.get("event.list") or [])
        if qb is None:
            return rows
        return [e for e in rows if e.get("qb") == qb]


# ── Lese-Assemblierung ────────────────────────────────────────────────────────


def _iso(value: Any) -> Any:
    """date/datetime → ISO-String; sonst unverändert (JSON-serialisierbar halten)."""
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _set(facts: Facts, key: str, value: Any, prov: FactProvenance) -> None:
    """Schreibt einen projizierten Fakt + Provenienz in das Facts-Objekt."""
    facts.values[key] = value
    facts._provenance[key] = prov


def _project_org(org: Organization, facts: Facts) -> None:
    """Stammdaten (org.*) + gespiegelte Leistungsflags (leistung.*)."""
    prov = FactProvenance(source="stammdaten", confidence=EXPLIZIT)
    for fact_key, column in _ORG_COLUMN_MAP.items():
        _set(facts, fact_key, getattr(org, column, None), prov)
    # §2.5: offers_aki/offers_phkp auf leistung.* spiegeln (Rückwärtskompatibilität).
    _set(facts, "leistung.aki", bool(getattr(org, "offers_aki", False)), prov)
    _set(facts, "leistung.phkp", bool(getattr(org, "offers_phkp", False)), prov)


def _project_leistung(org: Organization, db: Session, org_id: int, facts: Facts) -> None:
    """leistung.aki/leistung.phkp aus offers_aki/offers_phkp spiegeln (§2.5).

    Weitere leistung.*-Fakten (z. B. leistung.medikamentengabe) kommen aus
    org_facts und werden in _apply_org_facts eingespielt. Diese Projektion ist
    additiv; die Spiegelung ist deckungsgleich zu _project_org und hält den
    Namensraum auch dann konsistent, wenn _project_org-Map sich verschiebt.
    """
    prov = FactProvenance(source="stammdaten", confidence=EXPLIZIT)
    _set(facts, "leistung.aki", bool(getattr(org, "offers_aki", False)), prov)
    _set(facts, "leistung.phkp", bool(getattr(org, "offers_phkp", False)), prov)


def _project_staff(db: Session, org_id: int, facts: Facts) -> None:
    """staff.* aus den aktiven, nicht gelöschten Mitarbeitenden der Org.

    Schreibt zusätzlich ``staff.members`` (strukturierter Durchstich, §4.3) neben
    den vor-aggregierten staff.count/functions/qualifications. KEINE Schwellwert-
    Bewertung hier (UE-Stunden/8-J.-Rahmenfrist) — das ist P2-Regel-Logik.
    """
    members = (
        db.query(StaffMember)
        .filter(
            StaffMember.org_id == org_id,
            StaffMember.is_active.is_(True),
            StaffMember.deleted_at.is_(None),
        )
        .order_by(StaffMember.id)
        .all()
    )
    prov = FactProvenance(source="staff", confidence=EXPLIZIT)

    functions: set[str] = set()
    qualifications: set[str] = set()
    members_out: list[dict] = []
    for m in members:
        member_functions = [str(fn) for fn in (m.functions or []) if fn]
        for fn in member_functions:
            functions.add(fn)
        if m.primary_qualification:
            qualifications.add(str(m.primary_qualification))
        members_out.append(
            {
                "id": m.id,
                "functions": member_functions,
                "primary_qualification": m.primary_qualification,
                "qualification_date": _iso(m.qualification_date),
                "weiterbildung_ue": m.weiterbildung_ue,
                "additional_qualifications": list(m.additional_qualifications or []),
                "training_history": list(m.training_history or []),
                "employment_date": _iso(m.employment_date),
            }
        )

    _set(facts, "staff.count", len(members), prov)
    _set(facts, "staff.functions", sorted(functions), prov)
    _set(facts, "staff.qualifications", sorted(qualifications), prov)
    _set(facts, "staff.members", members_out, prov)


def _project_documents(db: Session, org_id: int, facts: Facts) -> None:
    """doc.released_slots + doc.released_templates aus freigegebenen Dokumenten.

    Nur Dokumente mit released_at IS NOT NULL und deleted_at IS NULL. Speist die
    P2-Prädikate ``has_document`` / „belegt"."""
    docs = (
        db.query(Document)
        .filter(
            Document.org_id == org_id,
            Document.released_at.isnot(None),
            Document.deleted_at.is_(None),
        )
        .all()
    )
    slots: list[str] = []
    templates: list[str] = []
    for d in docs:
        if d.slot_key and d.slot_key not in slots:
            slots.append(d.slot_key)
        if d.bound_template_id and d.bound_template_id not in templates:
            templates.append(d.bound_template_id)
    prov = FactProvenance(source="doc", confidence=EXPLIZIT)
    _set(facts, "doc.released_slots", sorted(slots), prov)
    _set(facts, "doc.released_templates", sorted(templates), prov)


def _project_events(db: Session, org_id: int, facts: Facts) -> None:
    """event.count (int) + event.by_qb (dict QBx->count) aus den Events der Org.

    Trägt zusätzlich event.list (Roh-Projektion für Facts.events(qb=...)). Events
    haben kein deleted_at im Modell → alle Org-Events zählen."""
    events = (
        db.query(Event)
        .filter(Event.org_id == org_id)
        .order_by(Event.id)
        .all()
    )
    by_qb: dict[str, int] = {}
    event_list: list[dict] = []
    for e in events:
        if e.qb_key:
            by_qb[e.qb_key] = by_qb.get(e.qb_key, 0) + 1
        event_list.append(
            {
                "id": e.id,
                "qb": e.qb_key,
                "event_type": e.event_type,
                "severity": e.severity,
                "status": e.status,
                "occurred_at": _iso(e.occurred_at),
            }
        )
    prov = FactProvenance(source="event", confidence=EXPLIZIT)
    _set(facts, "event.count", len(events), prov)
    _set(facts, "event.by_qb", by_qb, prov)
    _set(facts, "event.list", event_list, prov)


def _project_intake(db: Session, org_id: int, facts: Facts) -> None:
    """intake.<fact_key> aus intake_responses über intake_questions.fact_key.

    Robust, wenn noch keine intake_responses existieren (dann passiert nichts).
    Es wird das aktive (in_progress) bzw. — falls keines aktiv ist — das jüngste
    Assessment der Org herangezogen, damit ein konsistenter Antwortstand projiziert
    wird. Nur Fragen MIT gesetztem fact_key fließen ein.
    """
    assessment = (
        db.query(ReadinessAssessment)
        .filter(
            ReadinessAssessment.org_id == org_id,
            ReadinessAssessment.status == "in_progress",
        )
        .order_by(ReadinessAssessment.created_at.desc())
        .first()
    )
    if assessment is None:
        assessment = (
            db.query(ReadinessAssessment)
            .filter(ReadinessAssessment.org_id == org_id)
            .order_by(ReadinessAssessment.created_at.desc())
            .first()
        )
    if assessment is None:
        return

    rows = (
        db.query(IntakeResponse, IntakeQuestion)
        .join(IntakeQuestion, IntakeQuestion.id == IntakeResponse.question_id)
        .filter(
            IntakeResponse.org_id == org_id,
            IntakeResponse.assessment_id == assessment.id,
            IntakeQuestion.fact_key.isnot(None),
        )
        .all()
    )
    for response, question in rows:
        if not question.fact_key:
            continue
        key = question.fact_key
        if not key.startswith("intake."):
            key = f"intake.{key}"
        _set(
            facts,
            key,
            _intake_value(response),
            FactProvenance(
                source="intake",
                confidence=EXPLIZIT,
                source_ref_id=response.id,
            ),
        )


def _intake_value(response: IntakeResponse) -> Any:
    """Projiziert eine intake-Antwort auf einen kompakten Fakten-Wert.

    Bevorzugt das gecachte ``derived_signal``/die gewählten Optionen, fällt auf
    scale_value bzw. Freitext zurück — ohne Annahmen über nicht vorhandene Felder.
    """
    payload: dict[str, Any] = {}
    if response.selected_option_ids:
        payload["selected_option_ids"] = list(response.selected_option_ids)
    if response.scale_value is not None:
        payload["scale_value"] = response.scale_value
    if response.freetext:
        payload["freetext"] = response.freetext
    if response.derived_signal:
        payload["signal"] = response.derived_signal
    return payload


def _apply_org_facts(db: Session, org_id: int, facts: Facts) -> None:
    """Generische org_facts zuletzt einspielen (Konfliktregel §6.6).

    - ``confidence='explizit'`` gewinnt immer (überschreibt auch eine bereits aus
      einer Primärquelle projizierte Tatsache — Nutzer-Override).
    - ``confidence='abgeleitet'`` füllt nur Lücken (überschreibt eine bereits aus
      einer Primärquelle projizierte Tatsache NICHT).
    """
    rows = (
        db.query(OrgFact)
        .filter(OrgFact.org_id == org_id)
        .order_by(OrgFact.fact_key.asc())
        .all()
    )
    for f in rows:
        prov = FactProvenance(
            source=f.source,
            confidence=f.confidence,
            source_ref_id=f.source_ref_id,
            reason=f.reason,
            valid_at=f.valid_at,
        )
        if f.confidence == EXPLIZIT:
            _set(facts, f.fact_key, f.value_json, prov)
        elif f.fact_key not in facts.values:
            _set(facts, f.fact_key, f.value_json, prov)


def build_facts(db: Session, org_id: int) -> Facts:
    """Assembliert die vollständige Org-Wahrheit aus allen Quellen in EIN Facts.

    Rein lesend, deterministisch. Liefert ein leeres Facts (nur org_id), falls die
    Org nicht existiert — kein Fehler, damit Aufrufer robust bleiben.

    Reihenfolge (Konfliktregel §6.6): _project_org → _project_leistung →
    _project_staff → _project_documents → _project_events → _project_intake →
    _apply_org_facts (zuletzt: explizit überschreibt, abgeleitet füllt nur Lücken).
    """
    facts = Facts(org_id=org_id)

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org is not None:
        _project_org(org, facts)
        _project_leistung(org, db, org_id, facts)

    _project_staff(db, org_id, facts)
    _project_documents(db, org_id, facts)
    _project_events(db, org_id, facts)
    _project_intake(db, org_id, facts)
    _apply_org_facts(db, org_id, facts)

    return facts


# ── Schreibhelfer (einziger schreibender Pfad) ────────────────────────────────


def set_fact(
    db: Session,
    org_id: int,
    fact_key: str,
    value: Any,
    *,
    source: str,
    source_ref_id: int | None = None,
    confidence: str = EXPLIZIT,
    reason: str | None = None,
) -> OrgFact:
    """Upsert in org_facts (ein Fakt = ein Ort, UNIQUE(org_id, fact_key)).

    Respektiert ``explizit > abgeleitet`` (Konfliktregel §6.6): Ein vorhandener
    expliziter Fakt wird von einem abgeleiteten Schreibversuch NICHT überschrieben
    (der Nutzer-Override gewinnt). Gleiche oder höhere Konfidenz aktualisiert Wert
    + Metadaten. Idempotent: ist (value, source, confidence, reason) identisch zum
    Bestand, bleibt valid_at/Zeile unverändert. Persistiert ``reason``.
    Gibt die (neue oder bestehende) OrgFact-Zeile zurück.
    """
    existing = (
        db.query(OrgFact)
        .filter(OrgFact.org_id == org_id, OrgFact.fact_key == fact_key)
        .first()
    )

    if existing is not None:
        # Expliziter Bestand schlägt abgeleiteten Schreibversuch.
        if existing.confidence == EXPLIZIT and confidence == ABGELEITET:
            return existing
        # Idempotenz: identischer Stand → keine Mutation (valid_at bleibt stabil).
        if (
            existing.value_json == value
            and existing.source == source
            and existing.confidence == confidence
            and existing.source_ref_id == source_ref_id
            and existing.reason == reason
        ):
            return existing
        existing.value_json = value
        existing.source = source
        existing.source_ref_id = source_ref_id
        existing.confidence = confidence
        existing.reason = reason
        existing.valid_at = datetime.utcnow()
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    fact = OrgFact(
        org_id=org_id,
        fact_key=fact_key,
        value_json=value,
        source=source,
        source_ref_id=source_ref_id,
        confidence=confidence,
        reason=reason,
        valid_at=datetime.utcnow(),
    )
    db.add(fact)
    db.commit()
    db.refresh(fact)
    return fact


# ── Propagation intake → Fakt (§6.4) ──────────────────────────────────────────


def facts_from_intake(
    db: Session, org_id: int, assessment_id: int
) -> list[OrgFact]:
    """Projiziert alle intake_responses des Assessments → org_facts.

    Über ``intake_questions.fact_key`` — nur Fragen MIT gesetztem fact_key. Schreibt
    je Antwort ``set_fact(fact_key="intake.<fact_key>" (außer schon präfixiert),
    value=_intake_value(response), source='intake', source_ref_id=response.id,
    confidence='explizit', reason="aus Frage <item_code>/<question_key>")``.
    Idempotent (set_fact-Idempotenz greift bei Re-Trigger). Wird nach jedem
    intake-Antwort-Upsert getriggert (Architektur §3.4).
    """
    rows = (
        db.query(IntakeResponse, IntakeQuestion, ChecklistItem)
        .join(IntakeQuestion, IntakeQuestion.id == IntakeResponse.question_id)
        .join(ChecklistItem, ChecklistItem.id == IntakeQuestion.item_id)
        .filter(
            IntakeResponse.org_id == org_id,
            IntakeResponse.assessment_id == assessment_id,
            IntakeQuestion.fact_key.isnot(None),
        )
        .all()
    )
    written: list[OrgFact] = []
    for response, question, item in rows:
        if not question.fact_key:
            continue
        key = question.fact_key
        if not key.startswith("intake."):
            key = f"intake.{key}"
        reason = f"aus Frage {item.item_code}/{question.question_key}"
        fact = set_fact(
            db,
            org_id,
            key,
            _intake_value(response),
            source="intake",
            source_ref_id=response.id,
            confidence=EXPLIZIT,
            reason=reason,
        )
        written.append(fact)
    return written


# ── PII-Allowlist für die Fakten-API (§6, Risiko §12) ─────────────────────────
#
# STRIKTE Allowlist: nur diese Namensraum-Präfixe werden über GET/PUT /api/org/facts
# ausgeliefert bzw. überschrieben. Billing/Stripe/interne Felder sind NICHT
# allowlistet und werden gefiltert. Kontakt-PII über das Profil-Nötige hinaus wird
# durch eine explizite Sperrliste zusätzlich entfernt (Defense-in-Depth).
_FACT_ALLOWLIST_PREFIXES: tuple[str, ...] = (
    "org.",
    "leistung.",
    "staff.",
    "doc.",
    "event.",
    "intake.",
    "leitlinie.",
)
# Explizit gesperrte konkrete Keys trotz allowlisteten Präfixes (kein Leak von
# Kontakt-PII über das Profil-Nötige hinaus).
_FACT_DENYLIST_KEYS: frozenset[str] = frozenset(
    {
        "org.contact_email",
        "org.dsb_contact",
        "org.leitung_mobil",
        "org.phone",
    }
)


def is_fact_allowed(fact_key: str) -> bool:
    """True, wenn der fact_key über die Fakten-API ausgeliefert/gesetzt werden darf.

    Strikte Allowlist (Präfix) minus Denylist (konkrete Kontakt-PII-Keys).
    """
    if fact_key in _FACT_DENYLIST_KEYS:
        return False
    return any(fact_key.startswith(p) for p in _FACT_ALLOWLIST_PREFIXES)


# ── Vorbefüllung (prefill, §6.5) ──────────────────────────────────────────────


# Deklarative Frage→Fakt-Vorbefüllungs-Map. Schlüssel = question.fact_key (ohne
# 'intake.'-Präfix); Wert = Vorbefüllungs-Regel. P2 kann diese Map später in die
# Regel-Registry überführen. P1 liefert das Gerüst + Personal-/Stammdaten-Referenz.
#
# kind="function": option_keys aus der Funktion ableiten (staff_with_function);
#   matched_options = [option_key, …] bei Treffer, sonst []. Bool-Frage.
# kind="org_value": value aus einem org.*/leistung.*-fact_key übernehmen.
PREFILL_RULES: dict[str, dict[str, Any]] = {
    # Personal-Referenz: „Gibt es eine:n QMB?" → aus Mitarbeiterstamm.
    "staff.has_qmb": {
        "kind": "function",
        "function": "qmb",
        "true_option": "ja",
        "false_option": "nein",
        "reason": "aus Mitarbeiterstamm",
    },
    "staff.has_leitung": {
        "kind": "function",
        "function": "leitung",
        "true_option": "ja",
        "false_option": "nein",
        "reason": "aus Mitarbeiterstamm",
    },
    # Stammdaten-Referenz: Pflegesoftware aus den Org-Stammdaten.
    "org.pflegesoftware": {
        "kind": "org_value",
        "source_key": "org.pflegesoftware",
        "reason": "aus Stammdaten",
    },
}


def prefill_for_question(facts: Facts, question: IntakeQuestion) -> dict | None:
    """Liefert eine Vorbelegung {option_keys?|value?, source, reason} aus Facts.

    Falls die Frage über ihren fact_key (oder eine Vorbefüllungs-Regel) aus dem
    Profil ableitbar ist. Konservativ: liefert None, wenn nichts sicher ableitbar
    ist (lieber null als raten, Risiko §12). Bezieht Option-Keys NICHT aus der DB —
    die Map referenziert sie deklarativ; der Aufrufer mappt sie auf Option-IDs.
    """
    fact_key = question.fact_key
    if not fact_key:
        return None

    rule = PREFILL_RULES.get(fact_key)
    if rule is None:
        return None

    kind = rule.get("kind")
    if kind == "function":
        present = facts.staff_with_function(rule["function"])
        option_key = rule["true_option"] if present else rule["false_option"]
        return {
            "option_keys": [option_key],
            "source": "staff",
            "reason": rule["reason"],
        }
    if kind == "org_value":
        value = facts.get(rule["source_key"])
        if value is None:
            return None
        prov = facts.provenance(rule["source_key"])
        return {
            "value": value,
            "source": prov.source if prov else "stammdaten",
            "reason": rule["reason"],
        }
    return None


# ── Schnittstelle zu P2: Materialisierung abgeleiteter Fakten (§6.7) ───────────


def apply_derived_facts(
    db: Session, org_id: int, derivations: list[dict]
) -> list[OrgFact]:
    """Mappt P2-Derivations [{fact_key, value, reason}] auf set_fact(...).

    Schreibt mit ``source='inferiert'``, ``confidence='abgeleitet'``. Idempotent;
    respektiert explizit>abgeleitet (ein expliziter Bestand bleibt unangetastet).
    Derivations ohne ``fact_key`` werden übersprungen.
    """
    written: list[OrgFact] = []
    for d in derivations or []:
        fact_key = d.get("fact_key")
        if not fact_key:
            continue
        fact = set_fact(
            db,
            org_id,
            fact_key,
            d.get("value"),
            source="inferiert",
            confidence=ABGELEITET,
            reason=d.get("reason"),
        )
        written.append(fact)
    return written
