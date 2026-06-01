"""Regression-Tests fuer Issue #294 — Mail-Templates ohne broken Link.

Vor dem Fix nahm ``email_service._digest_rows_html`` einen ``base_url``-Parameter
entgegen, verwendete ihn aber nie. Folge: Digest-Zeilen waren reine Texte ohne
klickbaren Link; nur der separate "Zum Dashboard"-Button hing davon ab. Hier:
Sicherstellen, dass

  1. Jede Digest-Variante (weekly_overview, training_guard, event_routine_weekly,
     event_routine_monthly) mindestens einen vollqualifizierten ``http(s)://``-Link
     zur Frontend-Basis enthaelt, sobald ``frontend_base_url`` gesetzt ist.
  2. Jede Row mit nicht-leerem Text als klickbarer Link gerendert wird.
  3. Reset-/Verify-/Invite-/Mappe-Mails ihren uebergebenen URL im HTML enthalten.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.core.settings import settings
from app.services import email_service


BASE = "https://qpr.froehlichdienste.de"


class _Captor:
    """Faengt das gesendete HTML ab statt es per SMTP zu versenden."""

    def __init__(self) -> None:
        self.html: str | None = None
        self.subject: str | None = None

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(settings, "smtp_host", "smtp.example.com", raising=False)
        monkeypatch.setattr(settings, "smtp_user", "info@example.com", raising=False)
        monkeypatch.setattr(settings, "smtp_password", "secret", raising=False)
        monkeypatch.setattr(settings, "smtp_starttls", True, raising=False)
        monkeypatch.setattr(settings, "frontend_base_url", BASE, raising=False)

        captor = self

        class FakeSMTP:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def ehlo(self): pass
            def starttls(self): pass
            def login(self, *a): pass
            def send_message(self, msg):
                captor.html = msg.get_body(("html",)).get_content()
                captor.subject = msg["Subject"]

        monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)


# ─── 1) _digest_rows_html: Rows werden zu echten Links ────────────────────────

def test_digest_rows_html_links_each_row_when_base_url_set():
    rows = [
        {"category": "dokument", "text": "Hygieneplan abgelaufen", "extra": {}},
        {"category": "fortbildung", "text": "Pflichtbelehrung faellig", "extra": {"staff_id": 7}},
        {"category": "massnahme", "text": "Massnahme ueberfaellig", "extra": {"event_id": 42}},
    ]
    html = email_service._digest_rows_html(rows, base_url=BASE)
    # Jede Row muss zu einem Anchor mit vollqualifiziertem Link werden
    assert html.count("<a href=") == 3
    assert f"{BASE}/dokumente" in html
    assert f"{BASE}/mitarbeiter/7" in html
    assert f"{BASE}/ereignisse/42" in html


def test_digest_rows_html_without_base_url_does_not_emit_links():
    """Rueckwaerts-Kompatibilitaet: ohne base_url keine Anker (legacy)."""
    rows = [{"category": "dokument", "text": "Hygieneplan abgelaufen", "extra": {}}]
    html = email_service._digest_rows_html(rows, base_url="")
    assert "<a href=" not in html
    assert "Hygieneplan abgelaufen" in html


def test_digest_rows_html_empty_state_unchanged():
    html = email_service._digest_rows_html([], base_url=BASE)
    assert "Alles grün" in html


# ─── 2) Volle Digest-Mails: jede Variante hat einen Frontend-Link ─────────────

@pytest.fixture()
def _captor(monkeypatch):
    c = _Captor()
    c.install(monkeypatch)
    return c


def _has_fully_qualified_link(html: str) -> bool:
    return BASE in html and "<a href=" in html


def test_weekly_digest_contains_base_url_link(_captor):
    rows = [{"category": "dokument", "text": "X faellig", "extra": {}}]
    ok = email_service.send_weekly_digest(
        to=["a@b.de"],
        org_name="Testdienst",
        period_key="2026-W22",
        rows=rows,
        unsubscribe_url=f"{BASE}/unsubscribe?token=abc",
    )
    assert ok is True
    assert _has_fully_qualified_link(_captor.html or "")
    assert f"{BASE}/dashboard" in (_captor.html or "")  # CTA-Button
    assert f"{BASE}/dokumente" in (_captor.html or "")  # Row-Deeplink


def test_training_guard_contains_base_url_link(_captor):
    rows = [{"category": "fortbildung", "text": "UE-Defizit", "extra": {"staff_id": 3}}]
    ok = email_service.send_training_guard(
        to=["a@b.de"],
        org_name="Testdienst",
        period_key="2026-W22",
        rows=rows,
        unsubscribe_url=f"{BASE}/unsubscribe?token=abc",
    )
    assert ok is True
    assert f"{BASE}/mitarbeiter/3" in (_captor.html or "")


def test_event_routine_weekly_contains_base_url_link(_captor):
    rows = [{"category": "massnahme", "text": "M ueberfaellig", "extra": {"event_id": 9}}]
    ok = email_service.send_event_routine_weekly(
        to=["a@b.de"],
        org_name="Testdienst",
        period_key="2026-W22",
        rows=rows,
        unsubscribe_url=f"{BASE}/unsubscribe?token=abc",
    )
    assert ok is True
    assert f"{BASE}/ereignisse/9" in (_captor.html or "")


def test_event_routine_monthly_contains_base_url_link(_captor):
    rows = [{"category": "haeufung", "text": "Sturz x5", "extra": {}}]
    ok = email_service.send_event_routine_monthly(
        to=["a@b.de"],
        org_name="Testdienst",
        period_key="2026-05",
        rows=rows,
        unsubscribe_url=f"{BASE}/unsubscribe?token=abc",
    )
    assert ok is True
    assert f"{BASE}/ereignisse" in (_captor.html or "")
    assert f"{BASE}/dokumente" in (_captor.html or "")  # bestehender Deeplink im Body


# ─── 3) Transaktionale Mails: uebergebener URL muss vorkommen ─────────────────

def test_password_reset_mail_contains_full_url(_captor):
    url = f"{BASE}/reset-password?token=ABC"
    email_service.send_password_reset(
        to="u@example.com", name="Max", reset_url=url, expires_minutes=30
    )
    assert url in (_captor.html or "")


def test_email_verification_mail_contains_full_url(_captor):
    url = f"{BASE}/verify-email?token=XYZ"
    email_service.send_email_verification(
        to="u@example.com", name="Max", verify_url=url, expires_hours=24
    )
    assert url in (_captor.html or "")


def test_member_invite_mail_contains_full_url(_captor):
    reset = f"{BASE}/reset-password?token=INV"
    login = f"{BASE}/login"
    email_service.send_member_invite(
        to="u@example.com",
        name="Max",
        org_name="Testdienst",
        inviter_name="Anna",
        login_url=login,
        reset_url=reset,
    )
    html = _captor.html or ""
    assert reset in html
    assert login in html


def test_mappe_share_mail_contains_full_url(_captor):
    url = f"{BASE}/mappe/download?token=MPP"
    email_service.send_mappe_share(
        to="md@example.de",
        org_name="Testdienst",
        download_url=url,
        expires_at=datetime(2026, 6, 5, 12, 0),
    )
    assert url in (_captor.html or "")
