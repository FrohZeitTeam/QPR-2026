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
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.checklist import ChecklistItem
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
class Facts:
    """Schlanke Hülle über die assemblierte Org-Wahrheit (flache fact_keys)."""

    org_id: int
    values: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        """Wert eines fact_key oder ``default``, falls nicht gesetzt."""
        return self.values.get(key, default)

    def has(self, key: str) -> bool:
        """True, wenn der fact_key überhaupt gesetzt (auch mit Wert None) ist."""
        return key in self.values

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


# ── Lese-Assemblierung ────────────────────────────────────────────────────────


def _project_org(org: Organization, values: dict[str, Any]) -> None:
    """Stammdaten (org.*) + gespiegelte Leistungsflags (leistung.*)."""
    for fact_key, column in _ORG_COLUMN_MAP.items():
        values[fact_key] = getattr(org, column, None)
    # §2.5: offers_aki/offers_phkp auf leistung.* spiegeln (Rückwärtskompatibilität).
    values["leistung.aki"] = bool(getattr(org, "offers_aki", False))
    values["leistung.phkp"] = bool(getattr(org, "offers_phkp", False))


def _project_staff(db: Session, org_id: int, values: dict[str, Any]) -> None:
    """staff.* aus den aktiven, nicht gelöschten Mitarbeitenden der Org."""
    members = (
        db.query(StaffMember)
        .filter(
            StaffMember.org_id == org_id,
            StaffMember.is_active.is_(True),
            StaffMember.deleted_at.is_(None),
        )
        .all()
    )
    values["staff.count"] = len(members)

    functions: set[str] = set()
    qualifications: set[str] = set()
    for m in members:
        # functions ist eine JSON-Liste (Teilmenge von STAFF_FUNCTIONS).
        for fn in (m.functions or []):
            if fn:
                functions.add(str(fn))
        if m.primary_qualification:
            qualifications.add(str(m.primary_qualification))

    values["staff.functions"] = sorted(functions)
    values["staff.qualifications"] = sorted(qualifications)


def _project_intake(db: Session, org_id: int, values: dict[str, Any]) -> None:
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
        values[f"intake.{question.fact_key}"] = _intake_value(response)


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


def _apply_org_facts(db: Session, org_id: int, values: dict[str, Any]) -> None:
    """Generische org_facts zuletzt einspielen (Konfliktregel §2.3).

    - ``confidence='explizit'`` gewinnt immer (überschreibt abgeleitete Werte).
    - ``confidence='abgeleitet'`` füllt nur Lücken (überschreibt eine bereits aus
      einer Primärquelle projizierte Tatsache NICHT).
    """
    facts = (
        db.query(OrgFact)
        .filter(OrgFact.org_id == org_id)
        .order_by(OrgFact.fact_key.asc())
        .all()
    )
    for f in facts:
        if f.confidence == EXPLIZIT:
            values[f.fact_key] = f.value_json
        elif f.fact_key not in values:
            values[f.fact_key] = f.value_json


def build_facts(db: Session, org_id: int) -> Facts:
    """Assembliert die vollständige Org-Wahrheit aus allen Quellen in EIN Facts.

    Rein lesend. Liefert ein leeres Facts (nur org_id), falls die Org nicht
    existiert — kein Fehler, damit Aufrufer robust bleiben.
    """
    values: dict[str, Any] = {}

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org is not None:
        _project_org(org, values)

    _project_staff(db, org_id, values)
    _project_intake(db, org_id, values)
    _apply_org_facts(db, org_id, values)

    return Facts(org_id=org_id, values=values)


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
) -> OrgFact:
    """Upsert in org_facts (ein Fakt = ein Ort, UNIQUE(org_id, fact_key)).

    Respektiert ``explizit > abgeleitet``: Ein vorhandener expliziter Fakt wird
    von einem abgeleiteten Schreibversuch NICHT überschrieben (der Nutzer-Override
    gewinnt). Gleiche oder höhere Konfidenz aktualisiert Wert + Metadaten.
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
        existing.value_json = value
        existing.source = source
        existing.source_ref_id = source_ref_id
        existing.confidence = confidence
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
        valid_at=datetime.utcnow(),
    )
    db.add(fact)
    db.commit()
    db.refresh(fact)
    return fact
