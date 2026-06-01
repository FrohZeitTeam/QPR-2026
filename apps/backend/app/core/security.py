"""JWT-Erzeugung/-Verifizierung und Passwort-Hashing.

Access-Token als JWT, Refresh-Token als kryptografisch zufälliger String,
dessen SHA-256-Hash in der DB liegt. Damit kann ein DB-Leak nicht direkt
missbraucht werden.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256

import bcrypt
from jose import jwt

from app.core.settings import settings

# Production-Standard bcrypt-Rounds. 12 = ~250ms auf moderner CPU,
# guter Trade-off zwischen Security und Login-Latency. Erhoehen wenn
# Hardware schneller wird (z.B. 13/14 in 5-7 Jahren).
_BCRYPT_ROUNDS = 12


def hash_password(password: str) -> str:
    """bcrypt-Hash mit 12 Rounds. Format: ``$2b$12$...`` (60 chars).

    Direkter bcrypt-Wrapper — passlib 1.7.4 ist unmaintained und crasht
    auf bcrypt 5.x (Issue #297). Hash-Format ist byte-identisch mit
    altem passlib-Output, daher keine DB-Migration noetig.
    """
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    ).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify gegen bcrypt-Hash. Wrong-Password gibt ``False``, kein Raise.

    Wirft auch bei truncated/leerem Hash kein Exception — bcrypt.checkpw
    wuerde sonst ValueError werfen, was wir nicht bis in den Login-Handler
    durchreichen wollen.
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """True wenn Hash mit < ``_BCRYPT_ROUNDS`` Rounds erzeugt wurde.

    Genutzt fuer transparente Rehash-on-Login, wenn wir die Round-Zahl
    spaeter erhoehen. Bei kaputtem Format ebenfalls True (Hash neu setzen).
    """
    try:
        # bcrypt-Hash: $2b$<rounds>$<salt+hash>
        rounds = int(password_hash.split("$")[2])
        return rounds < _BCRYPT_ROUNDS
    except (IndexError, ValueError):
        return True


# Whitelist erlaubter JWT-Algorithmen. "none" wird so explizit blockiert,
# auch bei manipulierter Settings/ENV. RS256/ES256 später möglich, aber
# erfordert Key-Material — für jetzt nur HMAC-SHA.
_ALLOWED_JWT_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})


def _safe_algorithm() -> str:
    algo = settings.jwt_algorithm
    if algo not in _ALLOWED_JWT_ALGORITHMS:
        raise RuntimeError(
            f"Unzulässiger JWT-Algorithmus konfiguriert: {algo!r}. "
            f"Erlaubt: {sorted(_ALLOWED_JWT_ALGORITHMS)}"
        )
    return algo


def create_access_token(user_id: int, org_id: int, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": str(user_id),
        "org": org_id,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=_safe_algorithm())


def decode_access_token(token: str) -> dict:
    # Nur unsere Whitelist akzeptieren — blockt "alg: none"-Bypass selbst
    # bei manipulierter Settings.
    return jwt.decode(
        token, settings.secret_key, algorithms=sorted(_ALLOWED_JWT_ALGORITHMS)
    )


def create_refresh_token_value() -> str:
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()
