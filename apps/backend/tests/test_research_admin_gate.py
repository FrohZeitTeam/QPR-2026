"""Auth-Gate fuer /api/admin/research: nur ``is_admin=true`` darf rein.

Der Unterschied zur alten Welt: ``role=inhaber`` allein reicht NICHT mehr aus.
Der Inhaber jeder Kunden-Org bleibt sonst draussen — nur die R&D-Whitelist
(``users.is_admin``) hat Zugang.
"""
from __future__ import annotations

from app.models.user import User


def _set_admin(db, email: str, value: bool) -> None:
    u = db.query(User).filter(User.email == email).one()
    u.is_admin = value
    db.commit()


def test_inhaber_without_admin_flag_is_forbidden(
    client, onboarded_org, db_session
):
    """Default: frisch onboardeter Inhaber hat is_admin=False → 403."""
    _set_admin(db_session, onboarded_org["email"], False)

    r = client.get("/api/admin/research/questions")
    assert r.status_code == 403
    assert "Admin-Berechtigung" in r.json()["detail"]


def test_inhaber_with_admin_flag_passes(client, onboarded_org, db_session):
    """Mit is_admin=True → 200, gleiche Identitaet wie im 403-Fall oben."""
    _set_admin(db_session, onboarded_org["email"], True)

    r = client.get("/api/admin/research/questions")
    assert r.status_code == 200, r.text
    assert r.json() == []


def test_admin_flag_toggle_changes_access(
    client, onboarded_org, db_session
):
    """Flag wird gestrippt → sofort 403 (kein Token-Cache am Flag haengt)."""
    _set_admin(db_session, onboarded_org["email"], True)
    assert client.get("/api/admin/research/questions").status_code == 200

    _set_admin(db_session, onboarded_org["email"], False)
    assert client.get("/api/admin/research/questions").status_code == 403
