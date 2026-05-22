"""Tests: Anforderungs-Checklisten je Dokument + Individualisierungs-Freitext."""

import io

from app.services import doc_requirements as dr
from app.services import document_generator as dg
from app.services import mappe_slots


# ── Anforderungs-Katalog ─────────────────────────────────────────────────────

def test_every_slot_has_requirements():
    missing = [s.slot_key for s in mappe_slots.MAPPE_SLOTS if not dr.requirements_for_slot(s.slot_key)]
    assert missing == [], f"Slots ohne Anforderungs-Checkliste: {missing}"


def test_requirement_structure():
    reqs = dr.requirements_for_slot("qb5.hygieneplan")
    assert len(reqs) >= 3
    for r in reqs:
        assert set(r.keys()) == {"text", "pn", "norm", "only"}
        assert isinstance(r["text"], str) and r["text"]
        assert isinstance(r["pn"], bool)


def test_praxisnachweis_flag_present():
    # Medikamentenplan: aktuelle Verordnung ist nur per Praxisnachweis erfüllbar
    reqs = dr.requirements_for_slot("qb3.medikamentenplan")
    assert any(r["pn"] for r in reqs)


def test_requirements_for_template_resolves_via_slot():
    assert dr.requirements_for_template("hygieneplan") == dr.requirements_for_slot("qb5.hygieneplan")
    assert dr.requirements_for_template(None) == []


# ── API ──────────────────────────────────────────────────────────────────────

def test_slots_endpoint_includes_requirements(client, onboarded_org):
    slots = client.get("/api/mappe/slots").json()["slots"]
    hy = next(s for s in slots if s["slot_key"] == "qb5.hygieneplan")
    assert len(hy["requirements"]) >= 3
    assert "text" in hy["requirements"][0]


def test_document_requirements_endpoint_generated(client, onboarded_org):
    doc = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    r = client.get(f"/api/documents/{doc['id']}/requirements")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["slot_key"] == "qb5.hygieneplan"
    assert len(body["requirements"]) >= 3


def test_document_requirements_endpoint_upload(client, onboarded_org):
    up = client.post(
        "/api/documents",
        files={"file": ("hp.pdf", io.BytesIO(b"%PDF-1.4\n%%EOF\n"), "application/pdf")},
        data={"title": "Eigener HP", "doc_type": "hygieneplan", "slot_key": "qb5.hygieneplan"},
    ).json()
    r = client.get(f"/api/documents/{up['id']}/requirements").json()
    assert len(r["requirements"]) >= 3  # Self-Check-Kriterien für eigenes Dokument


# ── Individualisierungs-Freitext ─────────────────────────────────────────────

def test_individual_field_only_on_concept_templates():
    assert any(f["key"] == "individuelle_prozesse" for f in dg.get_template("hygieneplan").extra_fields)
    assert any(f["key"] == "individuelle_prozesse" for f in dg.get_template("qm_handbuch").extra_fields)
    # reine Blanko-Formulare bekommen es NICHT
    assert not any(f["key"] == "individuelle_prozesse" for f in dg.get_template("aufnahmebogen").extra_fields)


def test_individual_text_rendered_verbatim(client, onboarded_org):
    doc = client.post("/api/generator/generate", json={
        "template_id": "hygieneplan",
        "context": {"individuelle_prozesse": "Flaechendesinfektion mit Mittel X, Einwirkzeit 5 Min."},
    }).json()
    # im gespeicherten Kontext hinterlegt → beim Re-Render sichtbar
    assert doc["is_generated"] is True
    # direkt über build_html prüfen
    from types import SimpleNamespace
    org = SimpleNamespace(
        id=1, name="T", pruefteil="1a", ik_number="1", street="W", postal_code="1",
        city="S", country="DE", contact_email="a@b.de", legal_name=None, rechtsform=None,
        manager_name=None, dsb_name=None, dsb_contact=None, leitung_name="A",
        leitung_qualifikation=None, phone=None, website=None, traeger_name=None,
        leitung_mobil=None, stellv_leitung_name=None, stellv_leitung_qualifikation=None,
        hygiene_beauftragter=None, qmb_name=None, versorgungsgebiet=None,
        leistungsspektrum=None, pflegesoftware=None, subscription_tier="pilot",
    )
    t = dg.get_template("hygieneplan")
    html = dg.build_html(t, dg._build_context(org, t, {"individuelle_prozesse": "Mittel X, 5 Min"}))
    assert "Mittel X, 5 Min" in html
    assert "gelebte Prozess" in html
