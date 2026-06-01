"""Per-Org Failure-Isolation für die Cron-Loops (Issue #215).

Cron-Services (`funnel_service.run_funnel`, `expiry_reminder_service.run_expiry`)
duerfen NICHT durch eine einzige kaputte Org den ganzen Tageslauf abreissen.
Pattern: ``for org in orgs: try: handle(org) except: log + sentry.capture; continue``

Diese Tests simulieren je einen Lauf mit zwei Orgs, von denen eine eine Exception
wirft. Erwartet:
  - run() returnt ohne Exception
  - Die gesunde Org wird vollstaendig bedient
  - Result-Dict zaehlt ``ok=1, errors=1``
  - sentry_sdk.capture_exception wurde fuer die kaputte Org aufgerufen
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.core.security import hash_password
from app.core.settings import settings
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User
from app.services import expiry_reminder_service as ers
from app.services import funnel_service as fs


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _org(db, *, name: str, email: str) -> Organization:
    org = Organization(name=name, pruefteil="1a", subscription_tier="trial")
    db.add(org)
    db.flush()
    inhaber = User(
        org_id=org.id, email=email, password_hash=hash_password("x" * 12),
        first_name="Chef", last_name="In", role="inhaber", is_active=True,
    )
    db.add(inhaber)
    db.commit()
    return org


def _due_doc(db, org_id: int, owner_id: int, *, days_ahead: int = 30) -> Document:
    doc = Document(
        org_id=org_id, qb_key="QB5", doc_type="hygieneplan", title="Hygieneplan",
        original_filename="h.pdf", storage_key="k", content_type="application/pdf",
        size_bytes=10, sha256="abc", status="freigegeben",
        review_date=(datetime.utcnow().date() + timedelta(days=days_ahead)),
        responsible_user_id=owner_id,
    )
    db.add(doc)
    db.commit()
    return doc


class _SentryStub:
    """Minimaler Sentry-Stub: zaehlt capture_exception-Aufrufe."""
    def __init__(self) -> None:
        self.captured: list[BaseException] = []

    def capture_exception(self, exc: BaseException) -> None:
        self.captured.append(exc)


# ─── expiry_reminder_service ──────────────────────────────────────────────────


def test_expiry_reminder_isolates_per_org_failure(db_session, monkeypatch):
    """Eine kaputte Org killt nicht den Reminder-Lauf der anderen Orgs."""
    monkeypatch.setattr(settings, "smtp_host", "smtp.x", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@x", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "pw", raising=False)
    monkeypatch.setattr(
        settings, "frontend_base_url", "https://qpr.example", raising=False,
    )

    org_bad = _org(db_session, name="Pflege Bad", email="bad@example.com")
    org_good = _org(db_session, name="Pflege Good", email="good@example.com")
    bad_owner = (
        db_session.query(User).filter(User.org_id == org_bad.id).first()
    )
    good_owner = (
        db_session.query(User).filter(User.org_id == org_good.id).first()
    )
    _due_doc(db_session, org_bad.id, bad_owner.id, days_ahead=30)
    _due_doc(db_session, org_good.id, good_owner.id, days_ahead=30)

    sentry = _SentryStub()
    monkeypatch.setattr(ers, "sentry_sdk", sentry)

    sent_to: list[list[str]] = []

    def fake_digest(*, to, org_name, items, docs_url):
        # Bad-Org haendisch zur Explosion bringen.
        if org_name == "Pflege Bad":
            raise RuntimeError("simulierte kaputte Org (SMTP RecipientRefused o.ae.)")
        sent_to.append(list(to))
        return True

    monkeypatch.setattr(ers.email_service, "send_expiry_digest", fake_digest)

    # KEIN raise — der Cron-Service muss die Exception schlucken.
    result = ers.run_expiry(db_session)

    assert result["ok"] == 1, "gesunde Org muss als ok gezaehlt werden"
    assert result["errors"] == 1, "kaputte Org muss als error gezaehlt werden"
    assert result["reminders"] == 1, "nur gesunde Org bekommt Reminder vermerkt"
    assert len(result["durations"]) == 2, "Durations pro Org erfasst"
    assert sent_to == [["good@example.com"]], "gesunde Org bekommt Mail"
    assert len(sentry.captured) == 1, "kaputte Org wird an Sentry gemeldet"
    assert isinstance(sentry.captured[0], RuntimeError)


# ─── funnel_service ───────────────────────────────────────────────────────────


def test_funnel_isolates_per_org_failure_and_reports_sentry(db_session, monkeypatch):
    """Eine kaputte Org killt nicht den Funnel und wird an Sentry gemeldet."""
    monkeypatch.setattr(settings, "smtp_host", "smtp.x", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@x", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "pw", raising=False)
    monkeypatch.setattr(
        settings, "frontend_base_url", "https://qpr.example", raising=False,
    )

    org_bad = _org(db_session, name="Pflege Bad", email="bad-funnel@example.com")
    org_good = _org(db_session, name="Pflege Good", email="good-funnel@example.com")

    subjects: list[str] = []
    monkeypatch.setattr(
        fs.email_service, "send_lifecycle",
        lambda **k: subjects.append(k["subject"]) or True,
    )

    original_ctx = fs._ctx

    def boom_ctx(db, org, today):
        if org.id == org_bad.id:
            raise RuntimeError("simulierte fehlende Org-Antwort / NULL-Feld")
        return original_ctx(db, org, today)

    monkeypatch.setattr(fs, "_ctx", boom_ctx)

    sentry = _SentryStub()
    monkeypatch.setattr(fs, "sentry_sdk", sentry)

    result = fs.run_funnel(db_session)

    assert result["orgs"] == 2
    assert result["ok"] == 1
    assert result["errors"] == 1
    assert len(result["durations"]) == 2
    # Die gesunde Org bekommt ihre Welcome-Mail.
    assert any("Willkommen" in s for s in subjects)
    # Kaputte Org wird an Sentry gemeldet.
    assert len(sentry.captured) == 1
    assert isinstance(sentry.captured[0], RuntimeError)
