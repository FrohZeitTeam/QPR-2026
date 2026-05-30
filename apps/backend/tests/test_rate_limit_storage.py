"""Tests für den zentralen slowapi-Rate-Limit-Storage (Issue #217).

Hintergrund: Mit dem Default-Storage "memory://" hielte jeder uvicorn-Worker
einen eigenen Counter — bei 4 Workern würde z. B. das Login-Limit von 5/Minute
effektiv zu 20/Minute. Deshalb:

  1) `limiter_storage_uri` ist konfigurierbar (Default "memory://" in Dev/Tests).
  2) `Limiter` lässt sich mit einer redis://-URI initialisieren, OHNE dass
     dabei eine tatsächliche Redis-Verbindung aufgebaut wird (slowapi lädt
     das Backend lazy beim ersten Counter-Zugriff).
  3) Die Startup-Assertion `_require_central_limiter_storage_for_workers`
     verweigert den Start, wenn workers>1 (UVICORN_WORKERS / QPR_WORKERS)
     und der Storage leer/"memory://" ist.
"""

from __future__ import annotations

import pytest

from app.core.settings import settings


# ─── 1) Settings-Default ──────────────────────────────────────────────────────


def test_limiter_storage_uri_default_is_memory():
    """Default ist memory:// — kein redis-Connect in Dev/Tests."""
    assert settings.limiter_storage_uri == "memory://"


# ─── 2) Smoke: Limiter mit redis-URL initialisieren ──────────────────────────


def test_limiter_init_with_redis_uri_no_connect():
    """`Limiter(storage_uri="redis://...")` muss instanziierbar sein, ohne
    dass eine Redis-Verbindung aufgebaut wird (slowapi/limits sind lazy).

    Wir geben einen nicht-erreichbaren Host an und prüfen nur den Typ des
    Storage-Objekts — wären storage-Calls eager, würde der Init mit einem
    Connection-Error fehlschlagen.
    """
    from slowapi import Limiter
    from slowapi.util import get_remote_address

    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["240/minute"],
        storage_uri="redis://unreachable-host-for-test:6379/0",
    )

    # RedisStorage muss ohne Connect entstehen können.
    assert type(limiter._storage).__name__ == "RedisStorage"


# ─── 3) Startup-Assertion: workers>1 + memory:// → RuntimeError ──────────────


class TestRequireCentralLimiterStorage:
    """Decken die Fail-Fast-Logik in app.main ab."""

    def setup_method(self):
        # Ausgangs-Settings sichern, um Tests sauber zu isolieren.
        self._original_uri = settings.limiter_storage_uri

    def teardown_method(self):
        settings.limiter_storage_uri = self._original_uri

    def test_single_worker_passes_even_with_memory_storage(self, monkeypatch):
        """workers=1 → kein Fehler, auch mit memory://."""
        from app.main import _require_central_limiter_storage_for_workers

        monkeypatch.delenv("UVICORN_WORKERS", raising=False)
        monkeypatch.delenv("QPR_WORKERS", raising=False)
        settings.limiter_storage_uri = "memory://"

        # darf nicht raisen
        _require_central_limiter_storage_for_workers()

    @pytest.mark.parametrize("env_name", ["UVICORN_WORKERS", "QPR_WORKERS"])
    def test_multiple_workers_with_memory_storage_fails(self, monkeypatch, env_name):
        """workers>1 + memory:// → RuntimeError mit klarer Meldung."""
        from app.main import _require_central_limiter_storage_for_workers

        monkeypatch.delenv("UVICORN_WORKERS", raising=False)
        monkeypatch.delenv("QPR_WORKERS", raising=False)
        monkeypatch.setenv(env_name, "4")
        settings.limiter_storage_uri = "memory://"

        with pytest.raises(RuntimeError) as exc:
            _require_central_limiter_storage_for_workers()

        msg = str(exc.value)
        assert "LIMITER_STORAGE_URI" in msg
        assert "Worker" in msg or "worker" in msg

    def test_multiple_workers_with_empty_storage_fails(self, monkeypatch):
        """workers>1 + leerer Storage → RuntimeError (memory:// als Fallback)."""
        from app.main import _require_central_limiter_storage_for_workers

        monkeypatch.delenv("UVICORN_WORKERS", raising=False)
        monkeypatch.setenv("QPR_WORKERS", "4")
        settings.limiter_storage_uri = ""

        with pytest.raises(RuntimeError):
            _require_central_limiter_storage_for_workers()

    def test_multiple_workers_with_redis_storage_passes(self, monkeypatch):
        """workers>1 + redis:// → kein Fehler."""
        from app.main import _require_central_limiter_storage_for_workers

        monkeypatch.setenv("QPR_WORKERS", "4")
        settings.limiter_storage_uri = "redis://redis:6379/0"

        # darf nicht raisen
        _require_central_limiter_storage_for_workers()

    def test_invalid_workers_value_treated_as_one(self, monkeypatch):
        """Nicht-parsebare Worker-Env → behandelt wie 1 Worker, kein Fehler."""
        from app.main import _require_central_limiter_storage_for_workers

        monkeypatch.setenv("QPR_WORKERS", "not-a-number")
        settings.limiter_storage_uri = "memory://"

        # darf nicht raisen
        _require_central_limiter_storage_for_workers()
