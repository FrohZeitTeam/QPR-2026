"""Atomare Refresh-Token-Rotation (Issue #225).

Zwei parallele Refresh-Versuche mit demselben Token dürfen NIE zwei gültige
Branches in derselben Family erzeugen. Der Verlierer muss 401 bekommen und
die Family muss als Reuse revoked werden.

Echtes Threading auf einer SQLite-In-Memory-Connection ist nicht sinnvoll
(StaticPool, single writer). Wir testen die Atomarität deshalb auf der
Repository-Ebene direkt (zwei sequentielle claim-Calls = exakt das, was
ein gewonnener und ein verlorener Race in Postgres produziert) und den
End-to-End-Effekt über zwei /auth/refresh-Calls mit identischem Cookie.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.core.security import hash_refresh_token
from app.repositories.refresh_token_repository import (
    claim_and_revoke_refresh_session,
    create_refresh_session,
    get_refresh_session_by_hash,
)


def _seed_session(db, *, user_id: int = 1, token: str = "tok-xyz") -> tuple[str, str]:
    """Legt eine aktive RefreshToken-Zeile an und gibt (token_hash, family_id) zurück."""
    family_id = "fam-test-1"
    create_refresh_session(
        db,
        user_id=user_id,
        token_hash=hash_refresh_token(token),
        expires_at=datetime.utcnow() + timedelta(days=7),
        family_id=family_id,
    )
    return hash_refresh_token(token), family_id


def test_claim_and_revoke_returns_session_on_first_call(db_session):
    token_hash, family_id = _seed_session(db_session)

    claimed = claim_and_revoke_refresh_session(db_session, token_hash)

    assert claimed is not None
    assert claimed.family_id == family_id
    assert claimed.revoked_at is not None


def test_claim_and_revoke_returns_none_on_second_call(db_session):
    """Race-Simulation: zwei aufeinanderfolgende Claim-Calls mit demselben Hash.

    Genau einer gewinnt (rowcount==1), der zweite bekommt None — egal wie
    parallel die Calls in der Realität sind, UPDATE...WHERE revoked_at IS NULL
    serialisiert sie auf DB-Ebene.
    """
    token_hash, _ = _seed_session(db_session)

    first = claim_and_revoke_refresh_session(db_session, token_hash)
    second = claim_and_revoke_refresh_session(db_session, token_hash)

    assert first is not None
    assert second is None
    # Zeile ist exakt einmal revoked, nicht doppelt überschrieben.
    row = get_refresh_session_by_hash(db_session, token_hash)
    assert row is not None
    assert row.revoked_at == first.revoked_at


def test_claim_and_revoke_returns_none_for_unknown_hash(db_session):
    assert claim_and_revoke_refresh_session(db_session, "no-such-hash") is None


def test_parallel_refresh_one_wins_other_revokes_family(client, onboarded_org):
    """End-to-End: zwei /auth/refresh mit demselben Cookie → genau einer 200,
    der andere 401, danach ist die ganze Family widerrufen (auch der frisch
    ausgestellte neue Token kann nicht mehr refreshen)."""
    old_refresh = client.cookies.get("qpr_refresh")
    assert old_refresh

    # Erster Call: Rotation gewinnt → 200, neuer Refresh-Cookie gesetzt.
    r1 = client.post("/auth/refresh")
    assert r1.status_code == 200
    new_refresh = client.cookies.get("qpr_refresh")
    assert new_refresh and new_refresh != old_refresh

    # Zweiter Call mit dem ALTEN Token (Race-Verlierer): 401, Family revoked.
    client.cookies.set("qpr_refresh", old_refresh)
    r2 = client.post("/auth/refresh")
    assert r2.status_code == 401

    # Auch der frisch ausgestellte neue Token ist jetzt revoked (ganze Family).
    client.cookies.set("qpr_refresh", new_refresh)
    r3 = client.post("/auth/refresh")
    assert r3.status_code == 401


def test_refresh_unknown_token_is_401_not_reuse(client, onboarded_org):
    """Ein völlig unbekannter Refresh-Token darf KEINE Family-Revoke
    triggern (es gibt keine Family) — nur 401."""
    client.cookies.set("qpr_refresh", "totally-bogus-token-value")
    r = client.post("/auth/refresh")
    assert r.status_code == 401


@pytest.mark.parametrize("n_attempts", [3, 5])
def test_repeated_replay_after_rotation_stays_401(client, onboarded_org, n_attempts):
    """Mehrfaches Replay des alten Tokens nach Rotation bleibt 401 — und
    erzeugt keine neue gültige Session."""
    old_refresh = client.cookies.get("qpr_refresh")
    client.post("/auth/refresh")  # Rotation

    for _ in range(n_attempts):
        client.cookies.set("qpr_refresh", old_refresh)
        r = client.post("/auth/refresh")
        assert r.status_code == 401
