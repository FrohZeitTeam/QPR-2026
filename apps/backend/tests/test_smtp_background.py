"""Regression: SMTP-Versand läuft in BackgroundTasks, blockiert die Response nicht.

Issue #216 — synchroner smtplib-Versand blockierte FastAPI-Worker bis zu 15s.
Pattern wie in app/api/documents.py (BackgroundTasks.add_task).

Strategie der Tests
-------------------
TestClient führt BackgroundTasks im selben ASGI-Zyklus aus → eine echte „<500ms"-
Messung wäre nur mit echtem Uvicorn-Server zuverlässig. Stattdessen
1) patchen wir ``BackgroundTasks.add_task`` so, dass Tasks NICHT ausgeführt,
   sondern nur protokolliert werden, und
2) ersetzen die SMTP-Funktion durch einen Spion, der bei direktem Aufruf
   2s schlafen würde.

Wenn die Response weiterhin sofort zurückkommt (< 500ms) UND der Spion NICHT
direkt aufgerufen wurde (Sleep-Counter = 0), ist bewiesen, dass der Versand
korrekt asynchron geplant wurde — nicht synchron im Handler.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta

import pytest
from fastapi import BackgroundTasks

from app.core.settings import settings
from app.models.user import User
from app.repositories import email_verification_repository as ev_repo


@pytest.fixture()
def smtp_enabled(monkeypatch):
    """Aktiviert SMTP-Konfiguration (sonst greift der „nicht konfiguriert"-Zweig)."""
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "secret", raising=False)
    monkeypatch.setattr(settings, "frontend_base_url", "https://qpr.example.com", raising=False)
    yield


@pytest.fixture()
def background_spy(monkeypatch):
    """Sammelt alle add_task-Calls und unterdrückt deren Ausführung."""
    queued: list[tuple] = []
    original_add_task = BackgroundTasks.add_task

    def _spy(self, func, *args, **kwargs):
        queued.append((func, args, kwargs))
        # absichtlich NICHT die Originalmethode rufen — Task wird nur erfasst.

    monkeypatch.setattr(BackgroundTasks, "add_task", _spy)
    yield queued
    monkeypatch.setattr(BackgroundTasks, "add_task", original_add_task)


def _slow_sender(call_log: list):
    """Bauen einer Sende-Funktion, die bei sync-Aufruf 2s blockieren würde."""

    def _send(*args, **kwargs):
        call_log.append(("sync_called", time.monotonic()))
        time.sleep(2.0)
        return True

    return _send


# ── forgot-password ──────────────────────────────────────────────────────────


def test_forgot_password_schedules_smtp_in_background(
    client, onboarded_org, smtp_enabled, background_spy, monkeypatch
):
    """forgot-password: SMTP wird als BackgroundTask geplant, nicht synchron gerufen."""
    from app.services import email_service

    sync_calls: list = []
    monkeypatch.setattr(email_service, "send_password_reset", _slow_sender(sync_calls))

    t0 = time.monotonic()
    r = client.post("/auth/forgot-password", json={"email": onboarded_org["email"]})
    elapsed = time.monotonic() - t0

    assert r.status_code == 200, r.text
    # Response muss schnell sein — kein 2s-SMTP-Block.
    assert elapsed < 1.9, f"Response zu langsam: {elapsed:.2f}s (SMTP scheinbar synchron)"
    # SMTP-Funktion wurde NICHT synchron aufgerufen (sonst wäre sync_calls befüllt).
    assert sync_calls == [], "SMTP wurde synchron statt im Hintergrund aufgerufen"
    # …aber sehr wohl als BackgroundTask eingereiht (kommt vom add_task-Spy).
    queued_funcs = [q[0] for q in background_spy]
    assert email_service.send_password_reset in queued_funcs, (
        f"send_password_reset wurde nicht als BackgroundTask geplant: {queued_funcs}"
    )


# ── resend-verification ──────────────────────────────────────────────────────


def test_resend_verification_schedules_smtp_in_background(
    client, db_session, smtp_enabled, background_spy, monkeypatch
):
    """resend-verification: Versand läuft asynchron (kein 15s-Block im Handler)."""
    from app.services import email_service

    # Frisches Onboarding OHNE Verifikation, damit das Gate greift.
    payload = {
        "org_name": "Bgtask Verify GmbH",
        "pruefteil": "1a",
        "email": "bgverify@example.de",
        "password": "verysecret123",
        "first_name": "Bg",
        "last_name": "Task",
        "agb_accepted": True,
        "avv_accepted": True,
    }
    r0 = client.post("/api/org/onboard", json=payload)
    assert r0.status_code == 201, r0.text

    sync_calls: list = []
    monkeypatch.setattr(email_service, "send_email_verification", _slow_sender(sync_calls))

    t0 = time.monotonic()
    r = client.post("/api/me/resend-verification")
    elapsed = time.monotonic() - t0

    assert r.status_code == 200, r.text
    assert elapsed < 1.9, f"Response zu langsam: {elapsed:.2f}s"
    assert sync_calls == [], "Verification-SMTP wurde synchron statt im Hintergrund aufgerufen"
    queued_funcs = [q[0] for q in background_spy]
    assert email_service.send_email_verification in queued_funcs


# ── invite-member ────────────────────────────────────────────────────────────


def test_invite_member_schedules_smtp_in_background(
    client, onboarded_org, smtp_enabled, background_spy, monkeypatch
):
    """invite_member: SMTP der Einladungsmail läuft asynchron."""
    from app.services import email_service

    sync_calls: list = []
    monkeypatch.setattr(email_service, "send_member_invite", _slow_sender(sync_calls))

    t0 = time.monotonic()
    r = client.post(
        "/api/org/members/invite",
        json={
            "email": "neu.kollege@example.de",
            "first_name": "Neu",
            "last_name": "Kollege",
            "role": "pflegekraft",
        },
    )
    elapsed = time.monotonic() - t0

    assert r.status_code == 201, r.text
    assert elapsed < 1.9, f"Response zu langsam: {elapsed:.2f}s"
    assert sync_calls == [], "Invite-SMTP wurde synchron statt im Hintergrund aufgerufen"
    queued_funcs = [q[0] for q in background_spy]
    assert email_service.send_member_invite in queued_funcs


# ── onboard (verification-mail) ───────────────────────────────────────────────


def test_onboard_schedules_verification_smtp_in_background(
    client, smtp_enabled, background_spy, monkeypatch
):
    """Beim Onboarding wird die Bestätigungsmail in BackgroundTasks geplant."""
    from app.services import email_service

    sync_calls: list = []
    monkeypatch.setattr(email_service, "send_email_verification", _slow_sender(sync_calls))

    t0 = time.monotonic()
    r = client.post(
        "/api/org/onboard",
        json={
            "org_name": "Onboard Bgtask GmbH",
            "pruefteil": "1a",
            "email": "onboard.bg@example.de",
            "password": "verysecret123",
            "first_name": "On",
            "last_name": "Board",
            "agb_accepted": True,
            "avv_accepted": True,
        },
    )
    elapsed = time.monotonic() - t0

    assert r.status_code == 201, r.text
    assert elapsed < 1.9, f"Response zu langsam: {elapsed:.2f}s"
    assert sync_calls == [], "Onboard-Verification-SMTP wurde synchron statt im Hintergrund aufgerufen"
    queued_funcs = [q[0] for q in background_spy]
    assert email_service.send_email_verification in queued_funcs
