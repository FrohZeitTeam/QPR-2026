"""Lifecycle-Instrumentierung (Backend-Restart/Crash -> Sentry-Issue).

Hintergrund: Ein 7h-Restart-Loop blieb in Sentry unsichtbar, weil weder
Startup/Shutdown noch unhandled Exceptions ein Event erzeugten. Diese
Tests fixieren das Verhalten:
  - /health-Fail erzeugt error-Level capture_message.
  - unhandled Exception triggert capture_exception mit where=global_handler.
  - Startup-Lifecycle erzeugt einen info-Breadcrumb.

Wir injizieren sentry_sdk in sys.modules als Fake und setzen settings.sentry_dsn
auf einen Marker-Wert, damit der Sentry-Pfad in app/main.py aktiv wird, ohne
echte Netz-Calls zu machen.
"""

from __future__ import annotations

import sys
import types
from contextlib import contextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


class _Scope:
    def __init__(self) -> None:
        self.tags: dict[str, str] = {}
        self.extras: dict[str, object] = {}

    def set_tag(self, k: str, v: str) -> None:
        self.tags[k] = v

    def set_extra(self, k: str, v: object) -> None:
        self.extras[k] = v


class _FakeSentry:
    def __init__(self) -> None:
        self.messages: list[dict] = []
        self.exceptions: list[dict] = []
        self.tags: dict[str, str] = {}
        self._current_scope: _Scope | None = None

    def capture_message(self, msg: str, level: str = "info") -> None:
        self.messages.append(
            {
                "msg": msg,
                "level": level,
                "tags": dict(self._current_scope.tags) if self._current_scope else {},
                "extras": dict(self._current_scope.extras) if self._current_scope else {},
            }
        )

    def capture_exception(self, exc: BaseException) -> None:
        self.exceptions.append(
            {
                "type": type(exc).__name__,
                "tags": dict(self._current_scope.tags) if self._current_scope else {},
            }
        )

    def set_tag(self, k: str, v: str) -> None:
        self.tags[k] = v

    def flush(self, timeout: float = 0.0) -> None:  # noqa: D401
        return None

    @contextmanager
    def push_scope(self):
        scope = _Scope()
        prev = self._current_scope
        self._current_scope = scope
        try:
            yield scope
        finally:
            self._current_scope = prev


@pytest.fixture()
def fake_sentry(monkeypatch):
    fake = _FakeSentry()
    monkeypatch.setitem(sys.modules, "sentry_sdk", fake)  # type: ignore[arg-type]
    # Sentry-Pfad im main-Modul aktivieren.
    from app.core.settings import settings as _settings

    monkeypatch.setattr(_settings, "sentry_dsn", "https://example@sentry.local/1")
    return fake


def test_health_failure_emits_error_message(client, fake_sentry, monkeypatch) -> None:
    """Wenn /health 503 liefert, muss ein error-Level-Event raus."""
    # Atlas auf None setzen, damit der Healthcheck unhealthy ist.
    prev = client.app.state.atlas_repo
    client.app.state.atlas_repo = None
    try:
        response = client.get("/health")
        assert response.status_code == 503
    finally:
        client.app.state.atlas_repo = prev

    failures = [m for m in fake_sentry.messages if m["msg"] == "health_check_failed"]
    assert failures, f"erwartetes health_check_failed-Event fehlt: {fake_sentry.messages}"
    failure = failures[-1]
    assert failure["level"] == "error", failure
    assert failure["tags"].get("where") == "health_check"
    assert failure["tags"].get("atlas_loaded") == "false"


def test_unhandled_exception_captured_with_where_tag(fake_sentry) -> None:
    """Ein crashender Endpoint muss ein capture_exception mit where=global_handler erzeugen."""
    from app.main import app

    @app.get("/_boom_test_only")
    def _boom() -> dict:
        raise RuntimeError("simulated explosion")

    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/_boom_test_only")
        assert response.status_code == 500
    finally:
        # Route wieder entfernen, damit Folge-Tests nicht beeinflusst werden.
        app.router.routes = [
            r for r in app.router.routes if getattr(r, "path", "") != "/_boom_test_only"
        ]

    assert fake_sentry.exceptions, "capture_exception wurde nicht aufgerufen"
    last = fake_sentry.exceptions[-1]
    assert last["type"] == "RuntimeError"
    assert last["tags"].get("where") == "global_handler"


def test_startup_emits_info_breadcrumb(fake_sentry) -> None:
    """Beim FastAPI-Lifecycle-Start landet ein backend_startup_complete-Event in Sentry."""
    from app.main import app

    with TestClient(app):
        pass  # Lifecycle ein/aus.

    startups = [m for m in fake_sentry.messages if m["msg"] == "backend_startup_complete"]
    assert startups, f"erwartetes startup-Event fehlt: {fake_sentry.messages}"
    assert startups[-1]["level"] == "info"
