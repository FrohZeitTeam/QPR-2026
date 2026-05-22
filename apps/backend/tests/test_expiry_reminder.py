"""Tests für den Ablauf-/Wiedervorlage-Reminder-Mailversand."""

from datetime import datetime, timedelta

from app.core.settings import settings
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User
from app.services import expiry_reminder_service as ers
from app.core.security import hash_password


def _setup_org_with_due_doc(db, *, days_ahead: int):
    org = Organization(name="Pflege X", pruefteil="1a", subscription_tier="pro")
    db.add(org)
    db.flush()
    inhaber = User(
        org_id=org.id, email="chef@example.com", password_hash=hash_password("x" * 12),
        first_name="Chef", last_name="In", role="inhaber", is_active=True,
    )
    db.add(inhaber)
    db.flush()
    doc = Document(
        org_id=org.id, qb_key="QB5", doc_type="hygieneplan", title="Hygieneplan",
        original_filename="h.pdf", storage_key="k", content_type="application/pdf",
        size_bytes=10, sha256="abc", status="freigegeben",
        review_date=(datetime.utcnow().date() + timedelta(days=days_ahead)),
        responsible_user_id=inhaber.id,
    )
    db.add(doc)
    db.commit()
    return org, doc


def test_reminder_digest_sent_and_audited(db_session, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "smtp.x", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@x", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "pw", raising=False)
    monkeypatch.setattr(settings, "frontend_base_url", "https://qpr.froehlichdienste.de", raising=False)

    org, doc = _setup_org_with_due_doc(db_session, days_ahead=30)

    captured = {}

    def fake_digest(*, to, org_name, items, docs_url):
        captured["to"] = to
        captured["items"] = items
        return True

    monkeypatch.setattr(ers.email_service, "send_expiry_digest", fake_digest)

    result = ers.run_expiry(db_session)
    assert result["reminders"] == 1
    assert captured["to"] == ["chef@example.com"]
    assert captured["items"][0]["window"] == 30
    # Zweiter Lauf: idempotent, kein erneuter Versand
    captured.clear()
    result2 = ers.run_expiry(db_session)
    assert result2["reminders"] == 0
    assert "to" not in captured


def test_reminder_not_audited_when_send_fails(db_session, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "smtp.x", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@x", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "pw", raising=False)

    _setup_org_with_due_doc(db_session, days_ahead=14)
    monkeypatch.setattr(ers.email_service, "send_expiry_digest", lambda **k: False)

    result = ers.run_expiry(db_session)
    assert result["reminders"] == 0  # Fehlschlag → nicht vermerkt, Retry später
