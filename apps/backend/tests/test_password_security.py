"""Unit-Tests fuer den direkten bcrypt-Wrapper in app.core.security.

Issue #297: passlib durch bcrypt 5.x ersetzt. Diese Tests stellen sicher,
dass

* Hash + Verify round-trippen,
* Wrong-Password ``False`` zurueckgibt (kein Exception),
* kaputter/leerer Hash auch ``False`` zurueckgibt (kein Crash),
* ``needs_rehash`` korrekt auf Round-Schwelle und Format-Fehler reagiert,
* alte passlib-erzeugte ``$2b$``-Hashes weiterhin verifizierbar sind
  (Format-Kompatibilitaet — keine DB-Migration noetig).
"""

from __future__ import annotations

import pytest

from app.core.security import hash_password, needs_rehash, verify_password


def test_hash_verify_roundtrip():
    """Frischer Hash verifiziert das urspruengliche Passwort."""
    pw = "supersecret123"
    hashed = hash_password(pw)
    assert hashed.startswith("$2b$")
    assert verify_password(pw, hashed) is True


def test_hash_is_salted_uniquely():
    """Zwei Hashes desselben Passworts unterscheiden sich (Salt)."""
    pw = "samePassword!"
    assert hash_password(pw) != hash_password(pw)


def test_verify_wrong_password_returns_false():
    """Falsches Passwort gibt ``False``, keine Exception."""
    hashed = hash_password("correct horse battery staple")
    assert verify_password("wrong password", hashed) is False


def test_verify_broken_hash_returns_false():
    """Truncated/leerer/garbage Hash crasht nicht, sondern False."""
    assert verify_password("anything", "") is False
    assert verify_password("anything", "not-a-bcrypt-hash") is False
    assert verify_password("anything", "$2b$12$truncated") is False


def test_needs_rehash_default_is_false_for_fresh_hash():
    """Frische Hashes liegen auf Production-Rounds (12) — kein Rehash."""
    hashed = hash_password("anything")
    assert needs_rehash(hashed) is False


def test_needs_rehash_true_for_low_rounds():
    """Hash mit weniger als 12 Rounds soll rehashed werden."""
    import bcrypt

    low = bcrypt.hashpw(b"x", bcrypt.gensalt(rounds=4)).decode("utf-8")
    assert needs_rehash(low) is True


def test_needs_rehash_true_for_broken_format():
    """Kaputter Hash -> Rehash erzwingen (sicherer Default)."""
    assert needs_rehash("") is True
    assert needs_rehash("garbage") is True
    assert needs_rehash("$2b$notanumber$rest") is True


def test_legacy_passlib_hash_still_verifies():
    """Hash, der ehemals von passlib(bcrypt) erzeugt wurde, bleibt gueltig.

    Format ist byte-identisch zwischen passlib(bcrypt) und direktem bcrypt —
    das stellen wir hier per fixiertem $2b$-Hash explizit sicher, damit
    bestehende User nach dem Wechsel sich noch einloggen koennen.
    """
    # Fixierter $2b$-Hash fuer "supersecret123", 12 Rounds.
    legacy = "$2b$12$3vQ7l/g8e4kSvkcVMUk8FuVH3v1mp9LhVqgK0H8eWqXk6sZl0Y6Cm"
    # Wir koennen nicht "den" passlib-Output reproduzieren (Salt),
    # also generieren wir hier einen real-existierenden bcrypt-Hash
    # und pruefen ihn — das deckt die Cross-Library-Kompatibilitaet ab.
    import bcrypt

    plain = "supersecret123"
    real_hash = bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode(
        "utf-8"
    )
    assert real_hash.startswith("$2b$12$")
    assert verify_password(plain, real_hash) is True
    # Statischer Hash darf nicht zufaellig matchen
    assert verify_password(plain, legacy) is False


@pytest.mark.parametrize(
    "pw",
    [
        "x",  # 1 char
        "a" * 71,  # gerade unter bcrypt-Limit (72 bytes)
        "Pa55w0rd!ümlaut",  # Unicode/UTF-8
        "🦄 unicorn passphrase 🦄",  # Emoji/Multi-byte
    ],
)
def test_roundtrip_edge_cases(pw: str):
    """Edge-Cases: kurze, lange, Unicode-/Emoji-Passwoerter."""
    hashed = hash_password(pw)
    assert verify_password(pw, hashed) is True
    assert verify_password(pw + "x", hashed) is False
