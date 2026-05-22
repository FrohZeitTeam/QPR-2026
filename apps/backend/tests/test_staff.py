"""Tests Personalstamm (/api/staff) + Generator-Integration."""

from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import document_generator as dg


def test_staff_crud(client, onboarded_org):
    # anlegen
    r = client.post("/api/staff", json={
        "first_name": "Marlene", "last_name": "Brandt",
        "functions": ["leitung", "qmb", "unsinn"],  # 'unsinn' wird gefiltert
        "primary_qualification": "Exam. Pflegefachkraft",
        "weiterbildung_ue": 460,
    })
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["functions"] == ["leitung", "qmb"]  # ungültige Rolle entfernt

    # liste
    lst = client.get("/api/staff").json()
    assert any(s["id"] == sid for s in lst)

    # aktualisieren
    u = client.patch(f"/api/staff/{sid}", json={"functions": ["leitung"], "weiterbildung_ue": 500})
    assert u.status_code == 200
    assert u.json()["functions"] == ["leitung"]
    assert u.json()["weiterbildung_ue"] == 500

    # soft-delete
    assert client.delete(f"/api/staff/{sid}").status_code == 204
    assert all(s["id"] != sid for s in client.get("/api/staff").json())
    # 404 nach Löschen
    assert client.patch(f"/api/staff/{sid}", json={"first_name": "X"}).status_code == 404


def test_build_context_uses_staff_for_funktionstraeger(db_session):
    org = Organization(name="Pflege X", pruefteil="1a")  # keine Org-Funktionsträgerfelder
    db_session.add(org)
    db_session.flush()
    db_session.add(StaffMember(
        org_id=org.id, first_name="Max", last_name="Muster",
        functions=["leitung"], primary_qualification="PDL-Weiterbildung",
    ))
    db_session.add(StaffMember(
        org_id=org.id, first_name="Petra", last_name="Klein",
        functions=["qmb", "hygiene_beauftragter"], primary_qualification="QMB",
    ))
    db_session.commit()
    db_session.refresh(org)

    tdef = dg.get_template("organigramm")
    ctx = dg._build_context(org, tdef, None)
    org_ctx = ctx["org"]
    # Funktionsträger aus dem Personalstamm abgeleitet (Org-Felder leer)
    assert org_ctx["leitung_name"] == "Max Muster"
    assert org_ctx["leitung_qualifikation"] == "PDL-Weiterbildung"
    assert org_ctx["qmb_name"] == "Petra Klein"
    assert org_ctx["hygiene_beauftragter"] == "Petra Klein"
    # staff-Liste vorhanden, sortiert (Klein vor Muster)
    names = [s["name"] for s in org_ctx["staff"]]
    assert names == ["Petra Klein", "Max Muster"]
    assert "QMB" in org_ctx["staff"][0]["function_labels"]
