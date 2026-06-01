"""Tests fuer users.is_admin-Flag + admin_bootstrap + require_admin-Dependency.

Abgedeckte Faelle
-----------------
* Default fuer einen frisch angelegten User ist False.
* ENV-Bootstrap setzt is_admin=True nur fuer Mails aus der Whitelist.
* Idempotenz: zweiter Aufruf promotet niemanden mehr.
* /api/me liefert is_admin im Response-Body.
* require_admin: non-admin bekommt 403, admin bekommt 200.
"""
from __future__ import annotations

from datetime import datetime

from fastapi import Depends, FastAPI

from app.core.auth import CurrentContext, require_admin
from app.models.user import User
from app.services import admin_bootstrap


# ── Model-Default ───────────────────────────────────────────────────────────


def test_user_is_admin_defaults_to_false(client, onboarded_org, db_session):
    user = db_session.query(User).filter(
        User.email == onboarded_org["email"]
    ).one()
    assert user.is_admin is False


# ── /api/me liefert is_admin ────────────────────────────────────────────────


def test_me_response_contains_is_admin_false(client, onboarded_org):
    r = client.get("/api/me")
    assert r.status_code == 200, r.text
    body = r.json()
    assert "is_admin" in body
    assert body["is_admin"] is False


def test_me_response_contains_is_admin_true_after_promotion(
    client, onboarded_org, db_session
):
    user = db_session.query(User).filter(
        User.email == onboarded_org["email"]
    ).one()
    user.is_admin = True
    db_session.commit()

    r = client.get("/api/me")
    assert r.status_code == 200
    assert r.json()["is_admin"] is True


# ── Bootstrap-Whitelist ─────────────────────────────────────────────────────


def test_bootstrap_promotes_listed_email(client, onboarded_org, db_session):
    email = onboarded_org["email"]
    promoted = admin_bootstrap.ensure_admin_users(
        db_session, admin_emails=email
    )
    assert promoted == 1
    user = db_session.query(User).filter(User.email == email).one()
    assert user.is_admin is True


def test_bootstrap_is_idempotent(client, onboarded_org, db_session):
    email = onboarded_org["email"]
    admin_bootstrap.ensure_admin_users(db_session, admin_emails=email)
    second = admin_bootstrap.ensure_admin_users(db_session, admin_emails=email)
    assert second == 0


def test_bootstrap_ignores_non_listed_emails(
    client, onboarded_org, db_session
):
    other = User(
        email="not-admin@muster.de",
        password_hash="x",
        first_name="Nina",
        last_name="Normal",
        org_id=db_session.query(User).filter(
            User.email == onboarded_org["email"]
        ).one().org_id,
        role="pflegekraft",
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(other)
    db_session.commit()

    promoted = admin_bootstrap.ensure_admin_users(
        db_session, admin_emails=onboarded_org["email"]
    )
    assert promoted == 1
    db_session.refresh(other)
    assert other.is_admin is False


def test_bootstrap_empty_envelope_promotes_none(client, onboarded_org, db_session):
    assert admin_bootstrap.ensure_admin_users(db_session, admin_emails="") == 0
    assert admin_bootstrap.ensure_admin_users(db_session, admin_emails="   ") == 0


def test_bootstrap_handles_case_insensitive_match(
    client, onboarded_org, db_session
):
    # Mail in der Whitelist in Uppercase — Match muss trotzdem greifen.
    email_upper = onboarded_org["email"].upper()
    promoted = admin_bootstrap.ensure_admin_users(
        db_session, admin_emails=email_upper
    )
    assert promoted == 1


# ── require_admin-Dependency: 403 / 200 ─────────────────────────────────────


def _mount_admin_probe_route() -> FastAPI:
    """Klebt einen minimalen Probe-Endpoint an, der nur require_admin testet."""
    from app.main import app

    @app.get("/__test/admin-only", include_in_schema=False)
    def _probe(ctx: CurrentContext = Depends(require_admin)):  # noqa: B008
        return {"user_id": ctx.user.id, "is_admin": ctx.user.is_admin}

    return app


def test_require_admin_forbids_non_admin(client, onboarded_org):
    _mount_admin_probe_route()
    r = client.get("/__test/admin-only")
    assert r.status_code == 403
    assert "Admin-Berechtigung" in r.json()["detail"]


def test_require_admin_allows_admin(client, onboarded_org, db_session):
    _mount_admin_probe_route()
    user = db_session.query(User).filter(
        User.email == onboarded_org["email"]
    ).one()
    user.is_admin = True
    db_session.commit()

    r = client.get("/__test/admin-only")
    assert r.status_code == 200, r.text
    assert r.json()["is_admin"] is True
