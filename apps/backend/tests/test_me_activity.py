"""Aktivitäts-Feed GET /api/me/activity (R15: ersetzt den Fake-„Beispiel-Stream").

Deckt ab: echte Audit-Einträge mit deutschem Label, Ausschluss technischer
Actions (user.login), Tenant-Isolation, Limit-Klammer.
"""
from __future__ import annotations


def test_activity_zeigt_arbeit_mit_labels(client, onboarded_org):
    sid = client.post("/api/staff", json={"first_name": "Feed", "last_name": "Test"}).json()["id"]
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": "2026-01-15",
        "gueltig_bis": "2027-01-15",
    })

    rows = client.get("/api/me/activity").json()
    assert rows, "Audit-Aktionen aus dem Setup müssen erscheinen"
    labels = [r["label"] for r in rows]
    assert "Weiterbildung dokumentiert" in labels
    assert "Mitarbeiter:in angelegt" in labels
    # Login/Technik bleibt draußen
    assert all(not r["action"].startswith("user.login") for r in rows)
    # Neuestes zuerst
    assert rows == sorted(rows, key=lambda r: (r["at"], r["id"]), reverse=True) or len(rows) <= 1


def test_activity_limit_geklammert(client, onboarded_org):
    rows = client.get("/api/me/activity?limit=999").json()
    assert len(rows) <= 20


def test_activity_tenant_isolation(client, onboarded_org, second_org_client):
    client.post("/api/staff", json={"first_name": "Org1", "last_name": "Only"})
    rows = second_org_client.get("/api/me/activity").json()
    assert all("Org1" not in (r.get("detail") or "") for r in rows)
