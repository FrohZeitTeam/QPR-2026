"""Tests fuer Backup-Heartbeat + Health-Endpoint (Issue #222).

Wir patchen den ``last_at``-Zeitstempel ueber direkte AuditLog-Inserts
(Action ``backup_completed``) — so deckt der Test gleichzeitig den
Service als auch das Audit-Log-Schreib-Verhalten ab.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.models.audit_log import AuditLog
from app.services import backup_health


def _insert_heartbeat(db, *, created_at: datetime, tier: str = "local") -> None:
    """Heartbeat-Eintrag mit explizitem ``created_at`` (umgeht den
    Service-Default), damit wir gezielt das Alter eines vorhandenen
    Backups simulieren koennen."""
    entry = AuditLog(
        user_id=None,
        org_id=None,
        action=backup_health.BACKUP_COMPLETED_ACTION,
        entity_type="backup",
        payload_json={"tier": tier, "snapshot_id": "abc123"},
        created_at=created_at,
    )
    db.add(entry)
    db.commit()


def test_check_returns_unhealthy_when_no_heartbeat_exists(db_session):
    info = backup_health.check_last_backup_age(db_session)
    assert info["healthy"] is False
    assert info["last_at"] is None
    assert info["age_hours"] is None
    assert info["max_age_hours"] == backup_health.HEALTHY_MAX_AGE_HOURS


def test_check_healthy_when_recent_backup_exists(db_session):
    now = datetime.utcnow()
    _insert_heartbeat(db_session, created_at=now - timedelta(hours=2))
    info = backup_health.check_last_backup_age(db_session, now=now)
    assert info["healthy"] is True
    assert info["age_hours"] == 2.0
    assert info["tier"] == "local"
    assert info["last_at"] is not None


def test_check_unhealthy_when_backup_too_old(db_session):
    now = datetime.utcnow()
    # 30h > Default-Schwellwert 26h
    _insert_heartbeat(db_session, created_at=now - timedelta(hours=30))
    info = backup_health.check_last_backup_age(db_session, now=now)
    assert info["healthy"] is False
    assert info["age_hours"] == 30.0


def test_check_picks_most_recent_heartbeat(db_session):
    """Mehrere Eintraege — der juengste zaehlt."""
    now = datetime.utcnow()
    _insert_heartbeat(db_session, created_at=now - timedelta(hours=50), tier="local")
    _insert_heartbeat(db_session, created_at=now - timedelta(hours=3), tier="offsite-b2")
    _insert_heartbeat(db_session, created_at=now - timedelta(hours=20), tier="local")
    info = backup_health.check_last_backup_age(db_session, now=now)
    assert info["healthy"] is True
    assert info["age_hours"] == 3.0
    assert info["tier"] == "offsite-b2"


def test_record_backup_completed_writes_audit_log(db_session):
    backup_health.record_backup_completed(
        db_session, snapshot_id="snap-42", tier="offsite-b2",
    )
    entry = (
        db_session.query(AuditLog)
        .filter(AuditLog.action == backup_health.BACKUP_COMPLETED_ACTION)
        .one()
    )
    assert entry.entity_type == "backup"
    assert entry.org_id is None  # System-weit, nicht Tenant-gebunden
    assert entry.payload_json["snapshot_id"] == "snap-42"
    assert entry.payload_json["tier"] == "offsite-b2"
    assert "completed_at" in entry.payload_json


def test_record_then_check_roundtrip(db_session):
    backup_health.record_backup_completed(db_session, tier="local")
    info = backup_health.check_last_backup_age(db_session)
    assert info["healthy"] is True
    assert info["tier"] == "local"
    # Soeben geschrieben — Alter muss < 1h liegen
    assert info["age_hours"] is not None and info["age_hours"] < 1.0


def test_run_heartbeat_check_alerts_sentry_when_unhealthy(db_session, monkeypatch):
    """``run_heartbeat_check`` schickt Sentry-Capture bei healthy=False."""
    captured: list[tuple[str, str]] = []

    class _FakeSentry:
        def capture_message(self, msg, level="error"):
            captured.append((msg, level))

    monkeypatch.setattr(backup_health, "sentry_sdk", _FakeSentry())

    status = backup_health.run_heartbeat_check(db_session)
    assert status["healthy"] is False
    assert len(captured) == 1
    assert captured[0][1] == "error"
    assert "backup_heartbeat_unhealthy" in captured[0][0]


def test_run_heartbeat_check_silent_when_healthy(db_session, monkeypatch):
    captured: list[tuple[str, str]] = []

    class _FakeSentry:
        def capture_message(self, msg, level="error"):
            captured.append((msg, level))

    monkeypatch.setattr(backup_health, "sentry_sdk", _FakeSentry())

    _insert_heartbeat(db_session, created_at=datetime.utcnow() - timedelta(hours=1))
    status = backup_health.run_heartbeat_check(db_session)
    assert status["healthy"] is True
    assert captured == []


def test_run_heartbeat_check_works_without_sentry_sdk(db_session, monkeypatch):
    """Wenn das SDK fehlt, darf der Cron-Lauf nicht crashen."""
    monkeypatch.setattr(backup_health, "sentry_sdk", None)
    status = backup_health.run_heartbeat_check(db_session)
    # Kein Crash, healthy=False (kein Heartbeat in der DB) — alles erwartet.
    assert status["healthy"] is False


def test_endpoint_returns_503_when_unhealthy(client):
    """Endpoint setzt 503 bei healthy=False (kein Heartbeat in der DB)."""
    response = client.get("/api/health/backup")
    assert response.status_code == 503
    body = response.json()
    assert body["healthy"] is False
    assert body["last_at"] is None
    assert body["max_age_hours"] == backup_health.HEALTHY_MAX_AGE_HOURS


def test_endpoint_returns_200_when_healthy(client, db_session):
    _insert_heartbeat(db_session, created_at=datetime.utcnow() - timedelta(hours=1))
    response = client.get("/api/health/backup")
    assert response.status_code == 200
    body = response.json()
    assert body["healthy"] is True
    assert body["tier"] == "local"
    assert body["age_hours"] is not None
