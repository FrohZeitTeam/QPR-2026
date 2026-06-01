"""Tests fuer den MD-Stichtag-Funnel (T-30/T-14/T-7/T-1).

Wir mocken `email_service.send_email`, damit kein echter SMTP-Versand
ausgeloest wird. Zusaetzlich pinnen wir `settings.md_stichtag` auf einen
festen Wert, damit die Tests vom realen Datum entkoppelt sind.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from app.core.security import hash_password
from app.core.settings import settings
from app.models.md_funnel_send import MdFunnelSend
from app.models.organization import Organization
from app.models.user import User
from app.services import md_funnel_service as mfs


@pytest.fixture(autouse=True)
def _pin_stichtag(monkeypatch):
    """Stichtag deterministisch auf 2026-07-01 setzen."""
    monkeypatch.setattr(settings, "md_stichtag", "2026-07-01", raising=False)
    monkeypatch.setattr(settings, "frontend_base_url", "https://qpr.test", raising=False)
    monkeypatch.setattr(settings, "smtp_host", "smtp.x", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@x", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "pw", raising=False)


def _org(db, *, name: str = "Pflege Demo", **org_kw) -> Organization:
    base = dict(
        name=name,
        pruefteil="1a",
        subscription_tier="trial",
        created_at=datetime.utcnow() - timedelta(days=200),
    )
    base.update(org_kw)
    org = Organization(**base)
    db.add(org)
    db.flush()
    user = User(
        org_id=org.id,
        email=f"inhaber+{org.id}@example.com",
        password_hash=hash_password("very-secure-pw"),
        first_name="Maxima",
        last_name="Muster",
        role="inhaber",
        is_active=True,
    )
    db.add(user)
    db.commit()
    return org


def _capture_sends(monkeypatch) -> list[dict]:
    sent: list[dict] = []

    def _fake_send_email(**kwargs):
        sent.append(kwargs)
        return True

    monkeypatch.setattr(mfs.email_service, "send_email", _fake_send_email)
    return sent


def _now_for_milestone(key: str) -> datetime:
    """UTC-Datetime, das exakt im Soll-Fenster fuer den Milestone liegt."""
    days_before = {"T-30": 30, "T-14": 14, "T-7": 7, "T-1": 1}[key]
    return datetime.combine(date(2026, 7, 1) - timedelta(days=days_before), datetime.min.time())


# ─── T-30 -- trigger einmal, idempotent ─────────────────────────────────────


def test_t30_triggers_once(db_session, monkeypatch):
    sent = _capture_sends(monkeypatch)
    _org(db_session)

    result = mfs.run_daily(db_session, now=_now_for_milestone("T-30"))

    assert result["milestone"] == "T-30"
    assert result["sent"] == 1
    assert len(sent) == 1
    assert "30 Tage" in sent[0]["subject"]
    # Idempotenz-Marker liegt in der DB
    rows = db_session.query(MdFunnelSend).all()
    assert len(rows) == 1
    assert rows[0].milestone == "T-30"


def test_t30_idempotent_second_run(db_session, monkeypatch):
    sent = _capture_sends(monkeypatch)
    _org(db_session)

    mfs.run_daily(db_session, now=_now_for_milestone("T-30"))
    sent.clear()
    second = mfs.run_daily(db_session, now=_now_for_milestone("T-30"))

    assert second["sent"] == 0
    assert second["skipped_already"] == 1
    assert sent == []
    # Keine doppelten Zeilen
    assert db_session.query(MdFunnelSend).count() == 1


# ─── Opt-Out blockiert ──────────────────────────────────────────────────────


def test_opt_out_via_user_flag_blocks(db_session, monkeypatch):
    sent = _capture_sends(monkeypatch)
    org = _org(db_session)
    # Inhaber-User auf Opt-Out setzen
    user = db_session.query(User).filter(User.org_id == org.id).first()
    user.receive_md_funnel = False
    db_session.commit()

    result = mfs.run_daily(db_session, now=_now_for_milestone("T-30"))

    assert result["sent"] == 0
    assert result["skipped_opt_out"] == 1
    assert sent == []
    # KEINE md_funnel_sends-Zeile, da nichts versendet wurde
    assert db_session.query(MdFunnelSend).count() == 0


def test_org_lifecycle_opt_out_also_blocks(db_session, monkeypatch):
    """Eine Org mit lifecycle_opt_out=True erscheint nicht als Kandidatin."""
    sent = _capture_sends(monkeypatch)
    _org(db_session, lifecycle_opt_out=True)

    result = mfs.run_daily(db_session, now=_now_for_milestone("T-14"))

    assert result["candidates"] == 0
    assert result["sent"] == 0
    assert sent == []


# ─── Milestone-Auswahl ──────────────────────────────────────────────────────


def test_no_milestone_outside_window(db_session, monkeypatch):
    sent = _capture_sends(monkeypatch)
    _org(db_session)

    # 50 Tage vor Stichtag — kein Milestone ist faellig.
    too_early = datetime.combine(date(2026, 7, 1) - timedelta(days=50), datetime.min.time())
    result = mfs.run_daily(db_session, now=too_early)

    assert result["milestone"] is None
    assert result["sent"] == 0
    assert sent == []


def test_each_milestone_uses_its_template(db_session, monkeypatch):
    sent = _capture_sends(monkeypatch)
    org = _org(db_session)

    for key in ("T-30", "T-14", "T-7", "T-1"):
        mfs.run_daily(db_session, now=_now_for_milestone(key))

    subjects = [s["subject"] for s in sent]
    assert any("30 Tage" in s for s in subjects)
    assert any("2 Wochen" in s for s in subjects)
    assert any("1 Woche" in s for s in subjects)
    assert any("Morgen" in s for s in subjects)
    # 4 Eintraege in der Idempotenz-Tabelle, einer pro Milestone
    keys = {r.milestone for r in db_session.query(MdFunnelSend).filter(MdFunnelSend.org_id == org.id).all()}
    assert keys == {"T-30", "T-14", "T-7", "T-1"}


def test_catch_up_window_within_3_days(db_session, monkeypatch):
    """Auch wenn der Cron einen Tag spaeter laeuft (T-29), wird T-30 nachgeholt."""
    sent = _capture_sends(monkeypatch)
    _org(db_session)

    one_day_late = datetime.combine(date(2026, 7, 1) - timedelta(days=29), datetime.min.time())
    result = mfs.run_daily(db_session, now=one_day_late)

    assert result["milestone"] == "T-30"
    assert result["sent"] == 1
    assert len(sent) == 1
