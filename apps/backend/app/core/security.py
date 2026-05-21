"""JWT-Erzeugung/-Verifizierung und Passwort-Hashing.

Access-Token als JWT, Refresh-Token als kryptografisch zufälliger String,
dessen SHA-256-Hash in der DB liegt. Damit kann ein DB-Leak nicht direkt
missbraucht werden.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256

from jose import jwt
from passlib.context import CryptContext

from app.core.settings import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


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
