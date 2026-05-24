"""Unit-Tests für facts_service (Redesign AP2, Profil-Fakten-Speicher)."""

from __future__ import annotations

from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import facts_service as fs


def _org(db_session, org_id: int) -> Organization:
    org = db_session.query(Organization).filter(Organization.id == org_id).first()
    assert org is not None, f"Org {org_id} nicht gefunden"
    return org


# ── build_facts: Projektion der Primärquellen ─────────────────────────────────


def test_build_facts_projects_org_basics(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    facts = fs.build_facts(db_session, org_id)

    # Aus dem Onboarding-Payload (conftest._ONBOARD_PAYLOAD).
    assert facts.org_name == "Pflegedienst Muster GmbH"
    assert facts.get("org.pruefteil") == "1a"
    # Bequemlichkeits-Property + flacher Key sind deckungsgleich.
    assert facts.get("org.name") == facts.org_name


def test_build_facts_projects_ik_and_leistung_flags(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    org = _org(db_session, org_id)
    org.ik_number = "123456789"
    org.offers_aki = True
    org.offers_phkp = False
    org.pflegesoftware = "Vivendi"
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)

    assert facts.ik == "123456789"
    assert facts.get("org.ik") == "123456789"
    # offers_aki/offers_phkp werden auf leistung.* gespiegelt (§2.5).
    assert facts.get("leistung.aki") is True
    assert facts.offers_aki is True
    assert facts.get("leistung.phkp") is False
    assert facts.offers_phkp is False
    assert facts.pflegesoftware == "Vivendi"


def test_build_facts_projects_staff(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]
    db_session.add_all(
        [
            StaffMember(
                org_id=org_id,
                first_name="Anna",
                last_name="Leitung",
                functions=["leitung", "pflegefachkraft"],
                primary_qualification="Pflegefachkraft",
                is_active=True,
            ),
            StaffMember(
                org_id=org_id,
                first_name="Ben",
                last_name="Helfer",
                functions=["pflegehilfskraft"],
                is_active=True,
            ),
        ]
    )
    db_session.commit()

    facts = fs.build_facts(db_session, org_id)

    assert facts.staff_count == 2
    assert facts.staff_with_function("leitung") is True
    assert facts.staff_with_function("nicht_vorhanden") is False
    assert "Pflegefachkraft" in facts.get("staff.qualifications")


def test_build_facts_robust_without_intake(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    # Keine intake_responses/Assessments vorhanden → keine intake.*-Keys, kein Fehler.
    facts = fs.build_facts(db_session, org_id)

    assert not any(k.startswith("intake.") for k in facts.values)
    assert facts.staff_count == 0


def test_build_facts_unknown_org_is_empty_not_error(db_session):
    facts = fs.build_facts(db_session, org_id=999999)

    assert facts.org_id == 999999
    assert facts.org_name is None
    assert facts.staff_count == 0


# ── set_fact: Upsert + explizit-Override ──────────────────────────────────────


def test_set_fact_inserts_and_build_facts_picks_it_up(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    fs.set_fact(
        db_session,
        org_id,
        "leistung.medikamentengabe",
        True,
        source="manuell",
    )

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("leistung.medikamentengabe") is True


def test_set_fact_upsert_updates_existing(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    fs.set_fact(db_session, org_id, "digital.dokumentation", "teilweise", source="manuell")
    fact = fs.set_fact(
        db_session, org_id, "digital.dokumentation", "vollstaendig", source="manuell"
    )

    # Kein zweiter Datensatz (UNIQUE org_id+fact_key), Wert aktualisiert.
    rows = [
        f
        for f in db_session.query(fs.OrgFact).filter(fs.OrgFact.org_id == org_id).all()
        if f.fact_key == "digital.dokumentation"
    ]
    assert len(rows) == 1
    assert fact.value_json == "vollstaendig"


def test_set_fact_explizit_beats_abgeleitet(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    # Erst expliziter Nutzer-Override.
    fs.set_fact(
        db_session, org_id, "leistung.behandlungspflege", True,
        source="manuell", confidence=fs.EXPLIZIT,
    )
    # Abgeleiteter Schreibversuch darf NICHT überschreiben.
    fs.set_fact(
        db_session, org_id, "leistung.behandlungspflege", False,
        source="inferiert", confidence=fs.ABGELEITET,
    )

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("leistung.behandlungspflege") is True


def test_set_fact_explizit_overrides_abgeleitet(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    # Erst abgeleitet, dann explizit → explizit gewinnt.
    fs.set_fact(
        db_session, org_id, "leistung.wundversorgung", False,
        source="inferiert", confidence=fs.ABGELEITET,
    )
    fs.set_fact(
        db_session, org_id, "leistung.wundversorgung", True,
        source="manuell", confidence=fs.EXPLIZIT,
    )

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("leistung.wundversorgung") is True


def test_org_facts_explizit_overrides_derived_org_value(db_session, onboarded_org):
    org_id = onboarded_org["org_id"]

    # Expliziter org_fact auf einem bereits abgeleiteten Key (org.pflegesoftware)
    # überschreibt die Primärprojektion (§2.3 Konfliktregel).
    fs.set_fact(
        db_session, org_id, "org.pflegesoftware", "MediFox",
        source="manuell", confidence=fs.EXPLIZIT,
    )

    facts = fs.build_facts(db_session, org_id)
    assert facts.get("org.pflegesoftware") == "MediFox"
