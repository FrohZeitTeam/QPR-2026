"""Tests für Multi-Zugang / Träger-Bündel (#100):
Entitlement-Vererbung, Standort-Self-Service-Gating, Portfolio-Isolation.
"""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.core.auth import CurrentContext, require_usable_org
from app.models.organization import Organization
from app.models.user import User
from app.repositories.organization_repository import create_organization


def _set_tier(db, org_id: int, tier: str) -> None:
    o = db.get(Organization, org_id)
    o.subscription_tier = tier
    db.commit()


def _ctx_for(org_id: int) -> CurrentContext:
    # require_usable_org nutzt nur ctx.org_id; User darf minimal/transient sein.
    u = User(org_id=org_id, email="t@t.de", password_hash="x", first_name="A", last_name="B", role="inhaber")
    return CurrentContext(user=u, org_id=org_id, role="inhaber")


# ─── Entitlement-Vererbung (Unit) ────────────────────────────────────────────

class TestEntitlementInheritance:
    def test_standort_usable_when_parent_has_multi(self, db_session):
        traeger = create_organization(db_session, name="Träger", pruefteil="1a", subscription_tier="multi")
        standort = create_organization(
            db_session, name="Standort", pruefteil="1a",
            subscription_tier="standort", trial_ends_at=None, parent_org_id=traeger.id,
        )
        ctx = _ctx_for(standort.id)
        assert require_usable_org(ctx, db_session) is ctx  # kein 402

    def test_standort_blocked_when_parent_not_multi(self, db_session):
        traeger = create_organization(db_session, name="Träger", pruefteil="1a", subscription_tier="free")
        standort = create_organization(
            db_session, name="Standort", pruefteil="1a",
            subscription_tier="standort", trial_ends_at=None, parent_org_id=traeger.id,
        )
        with pytest.raises(HTTPException) as exc:
            require_usable_org(_ctx_for(standort.id), db_session)
        assert exc.value.status_code == 402

    def test_standort_blocked_when_parent_only_trial(self, db_session):
        # Träger nur Trial-Vorschau (pilot) → trägt KEINE Standorte
        traeger = create_organization(db_session, name="Träger", pruefteil="1a", subscription_tier="pilot")
        standort = create_organization(
            db_session, name="Standort", pruefteil="1a",
            subscription_tier="standort", trial_ends_at=None, parent_org_id=traeger.id,
        )
        with pytest.raises(HTTPException) as exc:
            require_usable_org(_ctx_for(standort.id), db_session)
        assert exc.value.status_code == 402

    def test_canceled_org_not_usable(self, db_session):
        # Regression (#100 Bug-Hunt K1): nach Kündigung setzt _deactivate tier="free".
        # 'free' MUSS als Nicht-Abo gelten → nach Trial-Ablauf 402, nicht dauerhaft frei.
        from datetime import datetime, timedelta
        org = create_organization(
            db_session, name="Gekündigt", pruefteil="1a",
            subscription_tier="free", trial_ends_at=datetime.utcnow() - timedelta(days=1),
        )
        with pytest.raises(HTTPException) as exc:
            require_usable_org(_ctx_for(org.id), db_session)
        assert exc.value.status_code == 402


# ─── Standort-Self-Service (API) ─────────────────────────────────────────────

class TestStandortEndpoint:
    def test_requires_multi(self, client, onboarded_org):
        # Frisch onboarded = pilot/Trial → kein Multi → 403
        r = client.post("/api/org/standorte", json={"name": "Standort Süd", "pruefteil": "1a"})
        assert r.status_code == 403, r.text

    def test_create_standort_with_multi(self, client, onboarded_org, db_session):
        _set_tier(db_session, onboarded_org["org_id"], "multi")
        r = client.post("/api/org/standorte", json={"name": "Standort Süd", "pruefteil": "1b"})
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["parent_org_id"] == onboarded_org["org_id"]
        st = db_session.get(Organization, body["id"])
        assert st.parent_org_id == onboarded_org["org_id"]
        assert st.subscription_tier == "standort"     # über Träger-Abo freigeschaltet
        assert st.trial_ends_at is None

    def test_standort_cannot_create_substandort(self, client, onboarded_org, db_session):
        _set_tier(db_session, onboarded_org["org_id"], "multi")
        st_id = client.post("/api/org/standorte", json={"name": "S1", "pruefteil": "1a"}).json()["id"]
        # Als Standort agieren (X-Org-Id): Standort hat kein Multi-Abo → 403 (keine Sub-Standorte)
        r = client.post("/api/org/standorte", json={"name": "S2", "pruefteil": "1a"}, headers={"X-Org-Id": str(st_id)})
        assert r.status_code == 403, r.text


# ─── Portfolio (API) ──────────────────────────────────────────────────────────

class TestBillingTierMapping:
    def test_tier_from_price_id(self, monkeypatch):
        from app.core.settings import settings
        from app.services import billing_service as bs
        monkeypatch.setattr(settings, "stripe_price_id", "price_single", raising=False)
        monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi", raising=False)

        multi = {"items": {"data": [{"price": {"id": "price_multi"}}]}}
        single = {"items": {"data": [{"price": {"id": "price_single"}}]}}
        assert bs._tier_for_subscription(multi) == "multi"
        assert bs._tier_for_subscription(single) == settings.stripe_plan_tier
        assert bs._tier_for_subscription({}) == settings.stripe_plan_tier  # Fallback

    def test_checkout_multi_503_when_unconfigured(self, monkeypatch):
        from app.core.settings import settings
        from app.services import billing_service as bs
        monkeypatch.setattr(settings, "stripe_price_id_multi", "", raising=False)
        with pytest.raises(HTTPException) as exc:
            bs._price_for_plan("multi")
        assert exc.value.status_code == 503


class TestCheckoutGuards:
    """Bug-Hunt #100 H1: Doppel-Abo verhindern + Standort darf kein Eigen-Abo."""

    def test_standort_cannot_self_checkout(self, client, onboarded_org, db_session):
        _set_tier(db_session, onboarded_org["org_id"], "multi")
        st_id = client.post(
            "/api/org/standorte", json={"name": "S1", "pruefteil": "1a"}
        ).json()["id"]
        # Standort versucht eigenes Abo → 409 (über Träger-Abo freigeschaltet)
        r = client.post("/api/billing/checkout", headers={"X-Org-Id": str(st_id)})
        assert r.status_code == 409, r.text

    def test_status_reports_is_standort(self, client, onboarded_org, db_session):
        _set_tier(db_session, onboarded_org["org_id"], "multi")
        st_id = client.post(
            "/api/org/standorte", json={"name": "S1", "pruefteil": "1a"}
        ).json()["id"]
        assert client.get("/api/billing/status").json()["is_standort"] is False
        st = client.get("/api/billing/status", headers={"X-Org-Id": str(st_id)}).json()
        assert st["is_standort"] is True

    def test_no_double_subscription(self, client, onboarded_org, db_session):
        org = db_session.get(Organization, onboarded_org["org_id"])
        org.stripe_subscription_id = "sub_existing"
        org.subscription_status = "active"
        org.subscription_tier = "pro"
        db_session.commit()
        r = client.post("/api/billing/checkout")
        assert r.status_code == 409, r.text


class TestPortfolio:
    def test_includes_home_and_standort(self, client, onboarded_org, db_session):
        _set_tier(db_session, onboarded_org["org_id"], "multi")
        client.post("/api/org/standorte", json={"name": "Standort Nord", "pruefteil": "1a"})
        r = client.get("/api/portfolio")
        assert r.status_code == 200, r.text
        body = r.json()
        names = [o["name"] for o in body["orgs"]]
        assert "Standort Nord" in names
        assert body["anzahl"] >= 2
        # Standort ist als solcher markiert
        st = next(o for o in body["orgs"] if o["name"] == "Standort Nord")
        assert st["is_standort"] is True

    def test_tenant_isolated(self, client, onboarded_org, second_org_client):
        body_b = second_org_client.get("/api/portfolio").json()
        names_b = [o["name"] for o in body_b["orgs"]]
        assert "Pflegedienst Muster GmbH" not in names_b  # Org A nicht sichtbar für Org B
