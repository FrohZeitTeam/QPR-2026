"""Tests Weiterbildungs-Tracker (/api/weiterbildungen) + Auto-Pilot (Issue #275).

Abgedeckte Faelle:
  - CRUD-Happy-Path
  - Validation (gueltig_bis < absolviert_am, unbekannter Typ)
  - Tenant-Isolation (fremde Org sieht/aendert/loescht nichts)
  - Role-Gate (Pflegekraft darf nicht mutieren)
  - Alerts-Endpoint (nur faellige Eintraege, sortiert)
  - Auto-Pilot-Service run_for_org (sammelt + audit_log + Idempotenz)
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from app.models.audit_log import AuditLog
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.models.user import User
from app.services.auto_pilot import weiterbildungs_tracker


# ─── Helper ──────────────────────────────────────────────────────────────────


def _create_staff(client) -> int:
    r = client.post(
        "/api/staff",
        json={
            "first_name": "Marlene",
            "last_name": "Brandt",
            "functions": ["leitung", "qmb"],
            "primary_qualification": "Exam. PFK",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _login_as_member(client, db_session, *, role: str, email: str) -> None:
    from app.core.security import hash_password
    from app.models.user_org_membership import UserOrgMembership

    org_user = db_session.query(User).filter(User.email == "inhaber@muster.de").one()
    org_id = org_user.org_id

    u = User(
        email=email,
        password_hash=hash_password("verysecret123"),
        first_name="M",
        last_name="X",
        org_id=org_id,
        role=role,
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(u)
    db_session.flush()
    db_session.add(UserOrgMembership(user_id=u.id, org_id=org_id, role=role))
    db_session.commit()

    client.cookies.clear()
    r = client.post(
        "/auth/login", json={"email": email, "password": "verysecret123"},
    )
    assert r.status_code == 200, r.text


# ─── CRUD ────────────────────────────────────────────────────────────────────


def test_weiterbildung_crud_happy_path(client, onboarded_org):
    sid = _create_staff(client)

    # CREATE
    r = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "erste-hilfe",
            "absolviert_am": "2026-01-15",
            "gueltig_bis": "2028-01-15",
            "notiz": "Kurs beim DRK",
            "nachweis_datei_url": "https://example.test/drk-bescheinigung.pdf",
        },
    )
    assert r.status_code == 201, r.text
    wb_id = r.json()["id"]
    assert r.json()["mitarbeiter_id"] == sid
    assert r.json()["weiterbildungs_typ"] == "erste-hilfe"

    # LIST (ohne Filter)
    lst = client.get("/api/weiterbildungen").json()
    assert any(w["id"] == wb_id for w in lst)

    # LIST (mit MA-Filter)
    lst_filtered = client.get(f"/api/weiterbildungen?mitarbeiter_id={sid}").json()
    assert len(lst_filtered) == 1
    assert lst_filtered[0]["id"] == wb_id

    # LIST (mit Typ-Filter)
    lst_typ = client.get("/api/weiterbildungen?typ=erste-hilfe").json()
    assert len(lst_typ) == 1

    lst_typ_empty = client.get("/api/weiterbildungen?typ=hygiene").json()
    assert lst_typ_empty == []

    # UPDATE
    u = client.put(
        f"/api/weiterbildungen/{wb_id}",
        json={"notiz": "DRK-Kurs Berlin", "gueltig_bis": "2028-06-30"},
    )
    assert u.status_code == 200
    assert u.json()["notiz"] == "DRK-Kurs Berlin"
    assert u.json()["gueltig_bis"] == "2028-06-30"

    # DELETE
    d = client.delete(f"/api/weiterbildungen/{wb_id}")
    assert d.status_code == 204
    assert client.get(f"/api/weiterbildungen").json() == []

    # nach Loeschen 404
    assert client.put(
        f"/api/weiterbildungen/{wb_id}", json={"notiz": "x"},
    ).status_code == 404
    assert client.delete(f"/api/weiterbildungen/{wb_id}").status_code == 404


# ─── Validation ──────────────────────────────────────────────────────────────


def test_nachweis_url_javascript_scheme_rejected(client, onboarded_org):
    """Regression #275: javascript:-Schema in nachweis_datei_url muss 422 sein.

    Hintergrund: Frontend rendert die URL direkt als <a href={...}>. Ohne
    Schema-Validator ist ``javascript:fetch('/api/me')`` ein Insider-XSS-
    Vektor (QMB → Inhaber). ``rel='noopener'`` schuetzt nicht gegen
    javascript:-Schemas.
    """
    sid = _create_staff(client)

    bad_urls = [
        "javascript:alert(1)",
        "JavaScript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "vbscript:msgbox",
        "file:///etc/passwd",
        "ftp://example.test/x",
    ]
    for url in bad_urls:
        r = client.post(
            "/api/weiterbildungen",
            json={
                "mitarbeiter_id": sid,
                "weiterbildungs_typ": "hygiene",
                "absolviert_am": "2026-01-15",
                "gueltig_bis": "2028-01-15",
                "nachweis_datei_url": url,
            },
        )
        assert r.status_code == 422, f"erwartet 422 fuer {url!r}: {r.text}"

    # http(s) und relative Pfade weiterhin akzeptiert
    for ok_url in [
        "https://example.test/nachweis.pdf",
        "http://intranet.local/nachweis.pdf",
        "/storage/nachweise/123.pdf",
        None,
        "",
    ]:
        body = {
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "hygiene",
            "absolviert_am": "2026-01-15",
            "gueltig_bis": "2028-01-15",
        }
        if ok_url is not None:
            body["nachweis_datei_url"] = ok_url
        r = client.post("/api/weiterbildungen", json=body)
        assert r.status_code == 201, f"erwartet 201 fuer {ok_url!r}: {r.text}"
        # cleanup, sonst kollidiert evtl. die UNIQUE-Constraint
        client.delete(f"/api/weiterbildungen/{r.json()['id']}")


def test_nachweis_url_javascript_scheme_rejected_on_update(client, onboarded_org):
    """Regression #275: javascript:-Schema im UPDATE muss 422 sein."""
    sid = _create_staff(client)
    r = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "hygiene",
            "absolviert_am": "2026-01-15",
            "gueltig_bis": "2028-01-15",
        },
    )
    wb_id = r.json()["id"]
    u = client.put(
        f"/api/weiterbildungen/{wb_id}",
        json={"nachweis_datei_url": "javascript:alert(1)"},
    )
    assert u.status_code == 422, u.text


def test_invalid_typ_rejected(client, onboarded_org):
    sid = _create_staff(client)
    r = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "unbekannt-quatsch",
            "absolviert_am": "2026-01-01",
            "gueltig_bis": "2027-01-01",
        },
    )
    assert r.status_code == 422


def test_gueltig_bis_before_absolviert_rejected(client, onboarded_org):
    sid = _create_staff(client)
    r = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "hygiene",
            "absolviert_am": "2026-05-01",
            "gueltig_bis": "2026-01-01",
        },
    )
    assert r.status_code == 422


def test_list_typ_filter_validates_enum(client, onboarded_org):
    r = client.get("/api/weiterbildungen?typ=quatsch")
    assert r.status_code == 422


# ─── Tenant-Isolation ────────────────────────────────────────────────────────


def test_tenant_isolation_create_with_foreign_staff_404(
    client, onboarded_org, second_org_client, db_session,
):
    # MA gehoert zu Org A (onboarded_org)
    sid_a = _create_staff(client)

    # Org B versucht, fuer fremde MA-ID eine Weiterbildung anzulegen
    r = second_org_client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid_a,
            "weiterbildungs_typ": "hygiene",
            "absolviert_am": "2026-01-01",
            "gueltig_bis": "2027-01-01",
        },
    )
    assert r.status_code == 404


def test_tenant_isolation_list_and_mutate(
    client, onboarded_org, second_org_client, db_session,
):
    sid = _create_staff(client)
    wb_id = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "brandschutz",
            "absolviert_am": "2026-01-01",
            "gueltig_bis": "2027-01-01",
            "nachweis_datei_url": "https://example.test/bs-nachweis.pdf",
        },
    ).json()["id"]

    # Org B sieht Org A's Eintraege nicht
    assert second_org_client.get("/api/weiterbildungen").json() == []
    # Org B kann Org A's Eintrag nicht updaten/loeschen
    assert second_org_client.put(
        f"/api/weiterbildungen/{wb_id}", json={"notiz": "hack"},
    ).status_code == 404
    assert second_org_client.delete(
        f"/api/weiterbildungen/{wb_id}",
    ).status_code == 404


# ─── Role-Gate ───────────────────────────────────────────────────────────────


def test_role_gate_pflegekraft_cannot_create(client, onboarded_org, db_session):
    sid = _create_staff(client)
    _login_as_member(client, db_session, role="pflegekraft", email="pk@muster.de")
    r = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "datenschutz",
            "absolviert_am": "2026-01-01",
            "gueltig_bis": "2027-01-01",
        },
    )
    assert r.status_code == 403


def test_role_gate_qmb_can_create(client, onboarded_org, db_session):
    sid = _create_staff(client)
    _login_as_member(client, db_session, role="qmb", email="qmb@muster.de")
    r = client.post(
        "/api/weiterbildungen",
        json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": "datenschutz",
            "absolviert_am": "2026-01-01",
            "gueltig_bis": "2027-01-01",
        },
    )
    assert r.status_code == 201


# ─── Alerts ──────────────────────────────────────────────────────────────────


def test_alerts_only_due_entries(client, onboarded_org):
    sid = _create_staff(client)
    today = date.today()

    # 1) bereits abgelaufen (1 Tag ueberfaellig) — soll im Alert
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "erste-hilfe",
        "absolviert_am": (today - timedelta(days=400)).isoformat(),
        "gueltig_bis": (today - timedelta(days=1)).isoformat(),
        "nachweis_datei_url": "https://example.test/eh-nachweis.pdf",
    })
    # 2) in 5 Tagen faellig — soll im Alert
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": (today - timedelta(days=300)).isoformat(),
        "gueltig_bis": (today + timedelta(days=5)).isoformat(),
    })
    # 3) erst in 90 Tagen faellig — NICHT im Alert (Default 30 Tage)
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "brandschutz",
        "absolviert_am": today.isoformat(),
        "gueltig_bis": (today + timedelta(days=90)).isoformat(),
        "nachweis_datei_url": "https://example.test/bs-nachweis.pdf",
    })

    alerts = client.get("/api/weiterbildungen/alerts").json()
    assert len(alerts) == 2
    # Sortierung: zuerst abgelaufen (negative tage_verbleibend)
    assert alerts[0]["weiterbildungs_typ"] == "erste-hilfe"
    assert alerts[0]["tage_verbleibend"] == -1
    assert alerts[1]["weiterbildungs_typ"] == "hygiene"
    assert alerts[1]["tage_verbleibend"] == 5
    assert alerts[0]["mitarbeiter_name"] == "Marlene Brandt"


def test_alerts_custom_window(client, onboarded_org):
    sid = _create_staff(client)
    today = date.today()
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "brandschutz",
        "absolviert_am": today.isoformat(),
        "gueltig_bis": (today + timedelta(days=60)).isoformat(),
        "nachweis_datei_url": "https://example.test/bs-nachweis.pdf",
    })
    # mit 90-Tage-Fenster jetzt sichtbar
    assert len(client.get("/api/weiterbildungen/alerts?days=90").json()) == 1
    # Default 30 Tage: nicht sichtbar
    assert client.get("/api/weiterbildungen/alerts").json() == []


def test_alerts_soft_deleted_staff_hidden(client, onboarded_org):
    sid = _create_staff(client)
    today = date.today()
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": today.isoformat(),
        "gueltig_bis": (today + timedelta(days=5)).isoformat(),
    })
    # Mitarbeiter:in soft-loeschen → Eintrag soll NICHT mehr im Alert auftauchen
    assert client.delete(f"/api/staff/{sid}").status_code == 204
    assert client.get("/api/weiterbildungen/alerts").json() == []


# ─── Auto-Pilot-Service ──────────────────────────────────────────────────────


def test_auto_pilot_run_for_org_collects_and_audits(db_session):
    # Org + User + Mitarbeiter + faelliger Eintrag direkt in DB anlegen
    org = Organization(name="Test Org", pruefteil="1a")
    db_session.add(org)
    db_session.flush()

    from app.core.security import hash_password
    db_session.add(User(
        email="inh@x.de", password_hash=hash_password("x"),
        first_name="A", last_name="B",
        org_id=org.id, role="inhaber", is_active=True,
    ))
    sm = StaffMember(
        org_id=org.id, first_name="Eva", last_name="Mustermann",
        functions=["leitung"],
    )
    db_session.add(sm)
    db_session.flush()

    today = date.today()
    wb = MitarbeiterWeiterbildung(
        org_id=org.id, mitarbeiter_id=sm.id,
        weiterbildungs_typ="erste-hilfe",
        absolviert_am=today - timedelta(days=300),
        gueltig_bis=today + timedelta(days=10),
    )
    db_session.add(wb)
    db_session.commit()

    # Lauf 1 — meldet
    res = weiterbildungs_tracker.run_for_org(db_session, org.id)
    assert res["count"] == 1
    assert res["skipped"] is False

    # Audit-Eintrag muss vorhanden sein
    audit = (
        db_session.query(AuditLog)
        .filter(
            AuditLog.org_id == org.id,
            AuditLog.action == "weiterbildung.alert_sent",
        )
        .all()
    )
    assert len(audit) == 1
    assert audit[0].payload_json["entry_ids"] == [wb.id]

    # Lauf 2 — Idempotenz, nichts Neues
    res2 = weiterbildungs_tracker.run_for_org(db_session, org.id)
    assert res2["skipped"] is True


def test_auto_pilot_skips_org_without_due_entries(db_session):
    org = Organization(name="No-Due Org", pruefteil="1a")
    db_session.add(org)
    db_session.commit()

    res = weiterbildungs_tracker.run_for_org(db_session, org.id)
    assert res["count"] == 0
    assert res["skipped"] is True


# ── A6-Härtung: Extern-Nachweis-Sperre (erste-hilfe / brandschutz) ─────────────


def test_extern_typ_ohne_nachweis_422(client, onboarded_org):
    sid = _create_staff(client)
    for typ in ("erste-hilfe", "brandschutz"):
        r = client.post("/api/weiterbildungen", json={
            "mitarbeiter_id": sid,
            "weiterbildungs_typ": typ,
            "absolviert_am": "2026-01-15",
            "gueltig_bis": "2028-01-15",
        })
        assert r.status_code == 422, f"{typ}: {r.text}"
        assert "extern" in r.json()["detail"].lower()


def test_extern_typ_mit_nachweis_201(client, onboarded_org):
    sid = _create_staff(client)
    r = client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "erste-hilfe",
        "absolviert_am": "2026-01-15",
        "gueltig_bis": "2028-01-15",
        "nachweis_datei_url": "/storage/nachweise/eh.pdf",
    })
    assert r.status_code == 201, r.text


def test_extern_nachweis_darf_nicht_per_update_entfernt_werden(client, onboarded_org):
    sid = _create_staff(client)
    wb_id = client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "brandschutz",
        "absolviert_am": "2026-01-15",
        "gueltig_bis": "2029-01-15",
        "nachweis_datei_url": "https://example.test/bs.pdf",
    }).json()["id"]
    u = client.put(f"/api/weiterbildungen/{wb_id}", json={"nachweis_datei_url": ""})
    assert u.status_code == 422


def test_interner_typ_ohne_nachweis_weiterhin_ok(client, onboarded_org):
    sid = _create_staff(client)
    r = client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": "2026-01-15",
        "gueltig_bis": "2027-01-15",
    })
    assert r.status_code == 201, r.text


def test_cert_endpoint_blockt_extern_themen(client, onboarded_org):
    r = client.post("/api/staff", json={"first_name": "Ext", "last_name": "Ern"})
    sid = r.json()["id"]
    for theme in ("Ersthelfer-Auffrischung", "Erste Hilfe Grundkurs", "Brandschutzhelfer-Ausbildung"):
        resp = client.post(f"/api/staff/{sid}/certificate", json={
            "theme": theme,
            "referent": "QMB T. Test",
            "inhalte": "Inhalte der Schulung laut Curriculum der Stelle",
            "bestaetigung": True,
        })
        assert resp.status_code == 422, f"{theme}: {resp.text}"
        assert "extern" in resp.json()["detail"].lower()


def test_alerts_nur_neuester_eintrag_pro_typ(client, onboarded_org):
    """R15-2: dokumentierte Auffrischung löscht die Mahnung — der abgelaufene
    Alt-Eintrag ist Historie und darf nicht weiter alarmieren."""
    sid = _create_staff(client)
    today = date.today()

    # Alt-Nachweis: abgelaufen vor 27 Tagen
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": (today - timedelta(days=392)).isoformat(),
        "gueltig_bis": (today - timedelta(days=27)).isoformat(),
    })
    alerts = client.get("/api/weiterbildungen/alerts").json()
    assert len(alerts) == 1

    # Auffrischung dokumentiert: gültig bis +364 Tage → Alarm verschwindet.
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "hygiene",
        "absolviert_am": (today - timedelta(days=1)).isoformat(),
        "gueltig_bis": (today + timedelta(days=364)).isoformat(),
    })
    alerts = client.get("/api/weiterbildungen/alerts").json()
    assert alerts == []

    # Anderer Typ bleibt unabhängig mahn-fähig.
    client.post("/api/weiterbildungen", json={
        "mitarbeiter_id": sid,
        "weiterbildungs_typ": "datenschutz",
        "absolviert_am": (today - timedelta(days=380)).isoformat(),
        "gueltig_bis": (today - timedelta(days=2)).isoformat(),
    })
    alerts = client.get("/api/weiterbildungen/alerts").json()
    assert [a["weiterbildungs_typ"] for a in alerts] == ["datenschutz"]
