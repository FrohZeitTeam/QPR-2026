"""Tests für den Lifecycle-E-Mail-Funnel."""

from datetime import datetime, timedelta

from app.core.security import hash_password
from app.core.settings import settings
from app.models.email_funnel import EmailFunnelSent
from app.models.organization import Organization
from app.models.user import User
from app.services import funnel_service as fs


def _enable_email(monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "smtp.x", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@x", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "pw", raising=False)
    monkeypatch.setattr(settings, "frontend_base_url", "https://qpr.froehlichdienste.de", raising=False)


def _org(db, **kw):
    base = dict(name="Pflege", pruefteil="1a", subscription_tier="trial",
                created_at=datetime.utcnow())
    base.update(kw)
    org = Organization(**base)
    db.add(org)
    db.flush()
    db.add(User(org_id=org.id, email="chef@example.com", password_hash=hash_password("x"*12),
                first_name="Chef", last_name="In", role="inhaber", is_active=True))
    db.commit()
    return org


def test_unsubscribe_token_roundtrip():
    t = fs.make_unsubscribe_token(42)
    assert fs.verify_unsubscribe_token(t) == 42
    assert fs.verify_unsubscribe_token("42.deadbeef") is None
    assert fs.verify_unsubscribe_token("garbage") is None


def test_welcome_sent_once(db_session, monkeypatch):
    _enable_email(monkeypatch)
    calls = []
    monkeypatch.setattr(fs.email_service, "send_lifecycle", lambda **k: calls.append(k["subject"]) or True)
    org = _org(db_session, created_at=datetime.utcnow())

    res = fs.run_funnel(db_session)
    assert "Willkommen bei QPR-2026" in calls
    assert res["sent"] >= 1
    # Idempotent: zweiter Lauf schickt 'welcome' nicht erneut
    calls.clear()
    fs.run_funnel(db_session)
    assert "Willkommen bei QPR-2026" not in calls


def test_activate_step_due_day2_without_assessment(db_session, monkeypatch):
    _enable_email(monkeypatch)
    subjects = []
    monkeypatch.setattr(fs.email_service, "send_lifecycle", lambda **k: subjects.append(k["subject"]) or True)
    _org(db_session, created_at=datetime.utcnow() - timedelta(days=3))

    fs.run_funnel(db_session)
    assert any("Readiness-Check" in s for s in subjects)


def test_trial_ending_step(db_session, monkeypatch):
    _enable_email(monkeypatch)
    subjects = []
    monkeypatch.setattr(fs.email_service, "send_lifecycle", lambda **k: subjects.append(k["subject"]) or True)
    _org(db_session, created_at=datetime.utcnow() - timedelta(days=12),
         trial_ends_at=datetime.utcnow() + timedelta(days=2))

    fs.run_funnel(db_session)
    assert any("Testzeitraum endet bald" in s for s in subjects)


def test_paid_org_gets_no_trial_steps(db_session, monkeypatch):
    _enable_email(monkeypatch)
    subjects = []
    monkeypatch.setattr(fs.email_service, "send_lifecycle", lambda **k: subjects.append(k["subject"]) or True)
    _org(db_session, subscription_tier="pro",
         created_at=datetime.utcnow() - timedelta(days=12),
         trial_ends_at=datetime.utcnow() + timedelta(days=2))

    fs.run_funnel(db_session)
    # Paid: nur welcome, keine Trial-/Aktivierungs-Stufen
    assert subjects == ["Willkommen bei QPR-2026"]


def test_opt_out_skips_org(db_session, monkeypatch):
    _enable_email(monkeypatch)
    calls = []
    monkeypatch.setattr(fs.email_service, "send_lifecycle", lambda **k: calls.append(1) or True)
    _org(db_session, lifecycle_opt_out=True)

    res = fs.run_funnel(db_session)
    assert res["sent"] == 0
    assert calls == []
