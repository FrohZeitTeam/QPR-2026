"""P1 §10 — Unit-Tests für build_facts: je Projektion + Konfliktregel + Provenienz.

Ergänzt test_facts_service.py um die neuen Projektionen (leistung/staff.members/
documents/events/intake), die Konfliktregel §6.6 und die Provenienz-Spur. Nutzt
direkte ORM-Inserts gegen die SQLite-Test-Session (Base.metadata.create_all).
"""

from __future__ import annotations

from datetime import date, datetime

from app.models.checklist import ChecklistAspect, ChecklistItem, ChecklistVersion
from app.models.document import Document
from app.models.event import Event
from app.models.intake import IntakeQuestion, IntakeResponse
from app.models.organization import Organization
from app.models.readiness import ReadinessAssessment
from app.models.staff_member import StaffMember
from app.services import facts_service as fs


def _org(db_session, org_id: int) -> Organization:
    org = db_session.query(Organization).filter(Organization.id == org_id).first()
    assert org is not None
    return org


def _make_version_item(db_session) -> tuple[int, ChecklistItem]:
    """Minimaler Katalog: version → aspect → item. Gibt (version_id, item)."""
    cv = ChecklistVersion(pruefteil="1a", version="t", valid_from=date(2026, 1, 1), is_active=True)
    db_session.add(cv)
    db_session.flush()
    aspect = ChecklistAspect(
        version_id=cv.id,
        qb_key="QB5",
        qb_title="QB5",
        aspect_code="QB5.3",
        aspect_title="A",
        sort_order=0,
    )
    db_session.add(aspect)
    db_session.flush()
    item = ChecklistItem(
        aspect_id=aspect.id,
        item_code="QB5.3.1",
        text="Item",
        sort_order=0,
    )
    db_session.add(item)
    db_session.flush()
    return cv.id, item


# ── je Projektion ─────────────────────────────────────────────────────────────


def test_project_org_with_provenance(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    facts = fs.build_facts(db_session, org_id)

    assert facts.get("org.name") == "Pflegedienst Muster GmbH"
    prov = facts.provenance("org.name")
    assert prov is not None and prov.source == "stammdaten" and prov.confidence == fs.EXPLIZIT


def test_project_leistung_mirrors_offer_flags(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    org = _org(db_session, org_id)
    org.offers_aki = True
    org.offers_phkp = False
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("leistung.aki") is True
    assert facts.get("leistung.phkp") is False
    assert facts.provenance("leistung.aki").source == "stammdaten"


def test_project_staff_members_structural(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    db_session.add_all(
        [
            StaffMember(
                org_id=org_id,
                first_name="Anna",
                last_name="Leitung",
                functions=["leitung", "qmb"],
                primary_qualification="Pflegefachkraft",
                qualification_date=date(2020, 1, 1),
                weiterbildung_ue=460,
                additional_qualifications=[{"title": "Wundexperte", "year": 2022}],
                training_history=[{"theme": "Hygiene", "date": "2024-03-01"}],
                employment_date=date(2019, 5, 1),
                is_active=True,
            ),
            StaffMember(
                org_id=org_id,
                first_name="Ben",
                last_name="Inaktiv",
                functions=["pflegehilfskraft"],
                is_active=False,  # darf NICHT zählen
            ),
        ]
    )
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)
    assert facts.staff_count == 1
    assert facts.get("staff.functions") == ["leitung", "qmb"]
    members = facts.get("staff.members")
    assert isinstance(members, list) and len(members) == 1
    m = members[0]
    assert m["functions"] == ["leitung", "qmb"]
    assert m["weiterbildung_ue"] == 460
    assert m["qualification_date"] == "2020-01-01"  # JSON-serialisierbar (ISO)
    assert m["additional_qualifications"] == [{"title": "Wundexperte", "year": 2022}]
    assert facts.provenance("staff.members").source == "staff"


def test_project_documents_released_only(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    db_session.add_all(
        [
            Document(
                org_id=org_id, doc_type="pflegekonzept", title="Freigegeben",
                original_filename="f.pdf", storage_key="k1", content_type="application/pdf",
                size_bytes=1, sha256="a" * 64, slot_key="qmh", bound_template_id="tmpl_qmh",
                released_at=datetime.utcnow(),
            ),
            Document(
                org_id=org_id, doc_type="pflegekonzept", title="Entwurf (nicht released)",
                original_filename="f.pdf", storage_key="k2", content_type="application/pdf",
                size_bytes=1, sha256="b" * 64, slot_key="andere",
                released_at=None,
            ),
            Document(
                org_id=org_id, doc_type="pflegekonzept", title="Gelöscht",
                original_filename="f.pdf", storage_key="k3", content_type="application/pdf",
                size_bytes=1, sha256="c" * 64, slot_key="geloescht",
                released_at=datetime.utcnow(), deleted_at=datetime.utcnow(),
            ),
        ]
    )
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("doc.released_slots") == ["qmh"]
    assert facts.get("doc.released_templates") == ["tmpl_qmh"]
    assert facts.has_document(slot_key="qmh") is True
    assert facts.has_document(slot_key="andere") is False
    assert facts.has_document(template_id="tmpl_qmh") is True
    assert facts.provenance("doc.released_slots").source == "doc"


def test_project_events_count_and_by_qb(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    db_session.add_all(
        [
            Event(org_id=org_id, event_type="beschwerde", severity="niedrig",
                  occurred_at=datetime.utcnow(), qb_key="QB1", title="E1", description="d"),
            Event(org_id=org_id, event_type="beschwerde", severity="niedrig",
                  occurred_at=datetime.utcnow(), qb_key="QB1", title="E2", description="d"),
            Event(org_id=org_id, event_type="beschwerde", severity="niedrig",
                  occurred_at=datetime.utcnow(), qb_key="QB2", title="E3", description="d"),
        ]
    )
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("event.count") == 3
    assert facts.get("event.by_qb") == {"QB1": 2, "QB2": 1}
    assert len(facts.events()) == 3
    assert len(facts.events(qb="QB1")) == 2
    assert facts.provenance("event.count").source == "event"


def test_project_intake_with_provenance(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    version_id, item = _make_version_item(db_session)
    q = IntakeQuestion(
        item_id=item.id, question_key="risk", prompt="Risiko?",
        input_kind="single", fact_key="risikoerfassung",
    )
    db_session.add(q)
    db_session.flush()
    a = ReadinessAssessment(org_id=org_id, version_id=version_id, status="in_progress")
    db_session.add(a)
    db_session.flush()
    resp = IntakeResponse(
        org_id=org_id, assessment_id=a.id, question_id=q.id,
        selected_option_ids=[], freetext="ja, vorhanden", derived_signal="stark",
    )
    db_session.add(resp)
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)
    val = facts.get("intake.risikoerfassung")
    assert val is not None and val["signal"] == "stark"
    assert facts.provenance("intake.risikoerfassung").source == "intake"


# ── Konfliktregel §6.6 ─────────────────────────────────────────────────────────


def test_conflict_explizit_org_fact_overrides_primary(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    fs.set_fact(db_session, org_id, "org.pflegesoftware", "MediFox",
                source="manuell", confidence=fs.EXPLIZIT)
    facts = fs.build_facts(db_session, org_id)
    assert facts.get("org.pflegesoftware") == "MediFox"
    assert facts.provenance("org.pflegesoftware").confidence == fs.EXPLIZIT


def test_conflict_abgeleitet_only_fills_gaps(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    org = _org(db_session, org_id)
    org.pflegesoftware = "Vivendi"  # Primärquelle gesetzt
    db_session.commit()
    # Abgeleiteter org_fact auf demselben Key darf NICHT überschreiben.
    fs.set_fact(db_session, org_id, "org.pflegesoftware", "Falsch",
                source="inferiert", confidence=fs.ABGELEITET)

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("org.pflegesoftware") == "Vivendi"
    assert facts.provenance("org.pflegesoftware").source == "stammdaten"


# ── Determinismus + match() ──────────────────────────────────────────────────


def test_build_facts_deterministic(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    a = fs.build_facts(db_session, org_id)
    b = fs.build_facts(db_session, org_id)
    assert a.values == b.values


def test_match_prefix_glob(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    facts = fs.build_facts(db_session, org_id)
    staff_keys = facts.match("staff.*")
    assert all(k.startswith("staff.") for k in staff_keys)
    assert "staff.count" in staff_keys
    exact = facts.match("org.name")
    assert list(exact.keys()) == ["org.name"]
