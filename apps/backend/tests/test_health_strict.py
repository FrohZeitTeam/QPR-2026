"""Verschärfter /health-Endpoint (Issue: 7h-Restart-Loop blieb unbemerkt).

/health gibt 503 zurück, wenn DB-Roundtrip oder Atlas-Loading fehlschlägt —
Docker-Healthcheck/Uptime-Kuma sehen den Defekt damit sofort statt nur das
'Prozess lebt'-Signal des Vorgängers.
"""

from __future__ import annotations


def test_health_returns_200_when_db_and_atlas_ok(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ok"
    assert body["db"]["ok"] is True
    assert body["atlas"]["loaded"] is True


def test_health_returns_503_when_db_broken(client, monkeypatch) -> None:
    """Wenn die DB nicht antwortet, ist die App nicht funktional — 503."""
    from app.db import session as session_mod

    class _ExplodingSession:
        def __enter__(self):
            raise RuntimeError("db connection refused (simulated)")

        def __exit__(self, *args):  # pragma: no cover — wird nicht erreicht
            return False

    monkeypatch.setattr(session_mod, "SessionLocal", lambda: _ExplodingSession())

    response = client.get("/health")
    assert response.status_code == 503, response.text
    body = response.json()
    assert body["status"] == "degraded"
    assert body["db"]["ok"] is False
    assert "error" in body["db"]


def test_health_returns_503_when_atlas_missing(client) -> None:
    """Ohne geladenen Atlas ist die App funktional leer — 503 ist korrekt."""
    prev = client.app.state.atlas_repo
    client.app.state.atlas_repo = None
    try:
        response = client.get("/health")
        assert response.status_code == 503, response.text
        body = response.json()
        assert body["status"] == "degraded"
        assert body["atlas"]["loaded"] is False
    finally:
        client.app.state.atlas_repo = prev
