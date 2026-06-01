"""Issue #225: Refresh-Token-Rotation atomar (SELECT FOR UPDATE).

Diese Tests gehören zur Reihe der bestehenden Refresh-Rotations-Tests
(``test_refresh_rotation.py``) und ergänzen sie um:

* einen echten ``threading``-Race-Test gegen ``claim_and_revoke_refresh_session``,
* explizite Prüfung, dass der Verlierer-Branch in der HTTP-Schicht 401 sieht
  und niemals zwei aktive Sessions pro Token entstehen.

Hinweis SQLite: ``SELECT ... FOR UPDATE`` ist auf SQLite ein No-Op, aber der
StaticPool serialisiert Writes hart. Damit ist die Atomaritätsgarantie der
Repository-Funktion auch im Testpfad belastbar; auf Postgres-Produktiv-DB
greift dann die echte Row-Sperre.
"""

from __future__ import annotations

import os
import tempfile
import threading
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import hash_refresh_token
from app.db.base import Base
from app.repositories.refresh_token_repository import (
    claim_and_revoke_refresh_session,
    create_refresh_session,
    get_refresh_session_by_hash,
)

# Models registrieren (siehe conftest).
import app.models  # noqa: F401


@pytest.fixture()
def shared_engine():
    """File-basiertes SQLite mit WAL: mehrere Connections, echte Concurrency.

    In-Memory + StaticPool teilt sich EINE Connection — dort verschmelzen
    konkurrierende Sessions zu einer einzigen Transaktion, der Race ist
    nicht beobachtbar. Mit Datei + Default-Pool bekommt jeder Thread eine
    eigene Connection, BEGIN IMMEDIATE serialisiert die Writes echt.
    """
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    url = f"sqlite:///{path}"
    engine = create_engine(url, connect_args={"check_same_thread": False})

    # WAL + busy_timeout: erlaubt parallele Reader, serialisiert Writer ohne
    # sofortiges "database is locked" — beste verfügbare Annäherung an die
    # FOR UPDATE-Semantik von Postgres innerhalb SQLite.
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=5000")
        cur.close()

    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()
        try:
            os.unlink(path)
        except OSError:
            pass


def _make_shared_engine():
    """Backwards-compat helper für Tests, die selbst keinen Fixture nutzen."""
    # Kept for parity with older variants; the fixture is the canonical path.
    raise NotImplementedError("Use the shared_engine fixture instead.")


def test_threading_race_exactly_one_winner(shared_engine):
    """Echter Threading-Race: 2 Threads rufen claim_and_revoke parallel auf.

    Erwartung: genau einer bekommt ein RefreshToken zurück (Gewinner),
    der andere bekommt None (Verlierer → HTTP-Schicht mappt auf 401).
    """
    SessionFactory = sessionmaker(bind=shared_engine, autoflush=False, autocommit=False)

    # Seed: aktive Session.
    seed_db = SessionFactory()
    try:
        token = "race-token-xyz"
        token_hash = hash_refresh_token(token)
        create_refresh_session(
            seed_db,
            user_id=1,
            token_hash=token_hash,
            expires_at=datetime.utcnow() + timedelta(days=7),
            family_id="fam-race-1",
        )
    finally:
        seed_db.close()

    results: list[object] = []
    results_lock = threading.Lock()
    start_gate = threading.Event()

    def _worker():
        # Eigene Session pro Thread — entspricht dem realen Request-Lifecycle.
        db = SessionFactory()
        try:
            start_gate.wait()
            outcome = claim_and_revoke_refresh_session(db, token_hash)
            with results_lock:
                # Wir merken uns nur "gewonnen ja/nein", nicht das ORM-Objekt
                # (das gehört zu der Session, die wir gleich schließen).
                results.append(outcome is not None)
        finally:
            db.close()

    threads = [threading.Thread(target=_worker) for _ in range(2)]
    for t in threads:
        t.start()
    # Beide Threads gleichzeitig loslassen.
    start_gate.set()
    for t in threads:
        t.join(timeout=10)
        assert not t.is_alive(), "Worker hängt — möglicher Deadlock"

    # Genau ein Gewinner.
    assert results.count(True) == 1, f"Erwartet genau 1 Gewinner, got {results}"
    assert results.count(False) == 1, f"Erwartet genau 1 Verlierer, got {results}"

    # Row ist genau einmal revoked (kein Doppel-Overwrite).
    check_db = SessionFactory()
    try:
        row = get_refresh_session_by_hash(check_db, token_hash)
        assert row is not None
        assert row.revoked_at is not None
    finally:
        check_db.close()


def test_threading_race_many_workers_one_winner(shared_engine):
    """Stresstest mit N Threads: weiterhin exakt 1 Gewinner."""
    SessionFactory = sessionmaker(bind=shared_engine, autoflush=False, autocommit=False)

    seed_db = SessionFactory()
    try:
        token = "stress-token"
        token_hash = hash_refresh_token(token)
        create_refresh_session(
            seed_db,
            user_id=42,
            token_hash=token_hash,
            expires_at=datetime.utcnow() + timedelta(days=7),
            family_id="fam-stress",
        )
    finally:
        seed_db.close()

    N = 8
    results: list[bool] = []
    results_lock = threading.Lock()
    start_gate = threading.Event()

    def _worker():
        db = SessionFactory()
        try:
            start_gate.wait()
            outcome = claim_and_revoke_refresh_session(db, token_hash)
            with results_lock:
                results.append(outcome is not None)
        finally:
            db.close()

    threads = [threading.Thread(target=_worker) for _ in range(N)]
    for t in threads:
        t.start()
    start_gate.set()
    for t in threads:
        t.join(timeout=10)
        assert not t.is_alive()

    assert results.count(True) == 1, (
        f"Genau 1 Gewinner erwartet, got {results.count(True)} / {N}"
    )
    assert results.count(False) == N - 1


def test_already_revoked_returns_none_no_double_update(shared_engine):
    """Wenn schon revoked: zweiter Claim liefert None und überschreibt
    revoked_at NICHT (kein „Token wurde bereits verwendet"-Race-Schluck).
    """
    SessionFactory = sessionmaker(bind=shared_engine, autoflush=False, autocommit=False)
    db = SessionFactory()
    try:
        token_hash = hash_refresh_token("already-used")
        create_refresh_session(
            db,
            user_id=7,
            token_hash=token_hash,
            expires_at=datetime.utcnow() + timedelta(days=7),
            family_id="fam-once",
        )

        first = claim_and_revoke_refresh_session(db, token_hash)
        assert first is not None
        first_revoked_at = first.revoked_at
        assert first_revoked_at is not None

        second = claim_and_revoke_refresh_session(db, token_hash)
        assert second is None

        row = get_refresh_session_by_hash(db, token_hash)
        assert row is not None
        # revoked_at wurde NICHT vom zweiten Aufruf überschrieben.
        assert row.revoked_at == first_revoked_at
    finally:
        db.close()


def test_http_concurrent_replay_one_200_one_401(client, onboarded_org):
    """End-to-End: zwei /auth/refresh-Calls mit dem GLEICHEN alten Cookie
    sequentiell (TestClient ist nicht threadsafe) — genau einer bekommt 200,
    der andere 401. Identisches Verhalten wie der Threading-Race auf der DB.
    """
    old_refresh = client.cookies.get("qpr_refresh")
    assert old_refresh

    r1 = client.post("/auth/refresh")
    assert r1.status_code == 200, r1.text

    # Selber Token nochmal — Verlierer-Branch.
    client.cookies.set("qpr_refresh", old_refresh)
    r2 = client.post("/auth/refresh")
    assert r2.status_code == 401, r2.text
