"""Google Identity Services — serverseitige Verifikation des ID-Tokens.

Der „Mit Google anmelden"-Button stellt im Browser ein ID-Token (JWT) aus.
Dieses Modul verifiziert es serverseitig gegen Googles öffentliche Schlüssel
(JWKS) — Signatur, Ablauf, Audience (= unsere Client-ID) und Issuer. Es ist
KEIN Client-Secret nötig (reiner ID-Token-Flow).

Bewusst ohne Zusatz-Abhängigkeit: nutzt python-jose (RS256) + httpx (JWKS),
beide bereits im Stack. Die Zertifikate werden mit ihrer max-age gecacht.
"""

from __future__ import annotations

import logging
import threading
import time

import httpx
from fastapi import HTTPException, status
from jose import JWTError, jwt

from app.core.settings import settings

logger = logging.getLogger("app.google_auth")

_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
_ISSUERS = ("https://accounts.google.com", "accounts.google.com")

_certs_cache: dict | None = None
_certs_expiry: float = 0.0
_lock = threading.Lock()

_INVALID = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Google-Anmeldung ungültig oder abgelaufen.",
)


def _fetch_certs(force: bool = False) -> dict:
    """Lädt (und cached) Googles JWKS. Cache-Dauer aus Cache-Control: max-age."""
    global _certs_cache, _certs_expiry
    now = time.time()
    with _lock:
        if not force and _certs_cache is not None and now < _certs_expiry:
            return _certs_cache
        resp = httpx.get(_CERTS_URL, timeout=5.0)
        resp.raise_for_status()
        _certs_cache = resp.json()
        ttl = 3600
        for part in resp.headers.get("cache-control", "").split(","):
            part = part.strip()
            if part.startswith("max-age="):
                try:
                    ttl = int(part.split("=", 1)[1])
                except ValueError:
                    pass
        _certs_expiry = now + max(ttl, 60)
        return _certs_cache


def _key_for(kid: str | None) -> dict | None:
    certs = _fetch_certs()
    keys = {k.get("kid"): k for k in certs.get("keys", [])}
    if kid in keys:
        return keys[kid]
    # Schlüssel evtl. rotiert → einmal frisch laden.
    certs = _fetch_certs(force=True)
    keys = {k.get("kid"): k for k in certs.get("keys", [])}
    return keys.get(kid)


def verify_id_token(credential: str) -> dict:
    """Verifiziert ein Google-ID-Token. Gibt die Claims zurück oder wirft 401/503.

    Geprüft werden Signatur (RS256), Audience (= Client-ID), Ablauf und Issuer.
    Zusätzlich muss die E-Mail vorhanden und von Google bestätigt sein.
    """
    if not settings.google_oauth_enabled:
        raise HTTPException(status_code=503, detail="Google-Login ist nicht konfiguriert.")
    if not credential:
        raise _INVALID
    try:
        header = jwt.get_unverified_header(credential)
    except JWTError:
        raise _INVALID from None
    key = _key_for(header.get("kid"))
    if key is None:
        raise _INVALID
    try:
        claims = jwt.decode(
            credential,
            key,
            algorithms=["RS256"],
            audience=settings.google_oauth_client_id,
            options={"verify_at_hash": False},
        )
    except JWTError as exc:
        logger.info("google_token_rejected", extra={"error": str(exc)})
        raise _INVALID from None

    if claims.get("iss") not in _ISSUERS:
        raise _INVALID
    email = (claims.get("email") or "").lower()
    email_verified = claims.get("email_verified")
    if not email or email_verified not in (True, "true"):
        raise _INVALID
    return claims


def identity_from_claims(claims: dict) -> dict:
    """Normalisiert die für uns relevanten Felder aus den ID-Token-Claims."""
    email = (claims.get("email") or "").lower()
    given = (claims.get("given_name") or "").strip()
    family = (claims.get("family_name") or "").strip()
    if not given and not family:
        # Fallback: 'name' aufteilen, sonst E-Mail-Lokalteil.
        name = (claims.get("name") or "").strip()
        if name:
            parts = name.split()
            given = parts[0]
            family = " ".join(parts[1:]) if len(parts) > 1 else ""
        else:
            given = email.split("@", 1)[0]
    return {
        "email": email,
        "sub": claims.get("sub"),
        "first_name": given or "—",
        "last_name": family or "—",
    }
