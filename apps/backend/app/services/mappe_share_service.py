"""Mappe-Share-Service (Issue #231).

Geschäftslogik des signierten 7-Tage-Mappen-Links:
  - ``create_share()``   — neuen Share mit kryptographisch starkem Token anlegen
  - ``validate_token()`` — Public-Token gegen DB prüfen (Ablauf, Revoke)
  - ``register_download()`` — Download-Zähler + Zeitstempel hochziehen
  - ``revoke()`` — Share vorzeitig widerrufen
  - ``list_shares_for_org()`` — Auflistung mit Status für die UI

Bewusst hier (nicht im Repo): die Status-Ableitung (active/expired/revoked/
downloaded) gehört in die fachliche Schicht, nicht in den dünnen Repo-Layer.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.mappe_share import MappeShare

# Gültigkeitsdauer eines Mappen-Shares. 7 Tage decken die typische Pre-Audit-
# Woche ab — länger sollten wir Patientendaten nicht öffentlich verfügbar halten.
SHARE_TTL_DAYS: int = 7


def create_share(
    db: Session,
    *,
    org_id: int,
    recipient_email: str,
    created_by_user_id: int | None,
    now: datetime | None = None,
) -> MappeShare:
    """Erzeugt einen neuen Mappen-Share-Datensatz.

    Das Token (``secrets.token_urlsafe(48)`` → 64 URL-sichere Zeichen) ist
    kryptographisch zufällig und damit nicht ratbar. Es wird im Klartext in
    der DB abgelegt — bewusst, denn der Public-Endpoint muss es per Lookup
    auflösen können (anders als z. B. Password-Reset, wo wir vom User wieder
    eine Sitzung herstellen können). Schutz: der Token ist die einzige Kennung,
    die Tabelle ist nur über X-Org-Id-Auth lesbar.
    """
    now = now or datetime.utcnow()
    share = MappeShare(
        org_id=org_id,
        recipient_email=recipient_email.strip().lower(),
        signed_token=secrets.token_urlsafe(48),
        expires_at=now + timedelta(days=SHARE_TTL_DAYS),
        download_count=0,
        created_by_user_id=created_by_user_id,
        created_at=now,
    )
    db.add(share)
    db.commit()
    db.refresh(share)
    return share


def get_by_token(db: Session, token: str) -> MappeShare | None:
    """Reines DB-Lookup ohne Validierung — nutzen Endpoints nicht direkt."""
    if not token:
        return None
    return db.query(MappeShare).filter(MappeShare.signed_token == token).first()


def validate_token(
    db: Session,
    token: str,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Prüft Token und liefert den Share. Wirft ``ValueError`` bei ungültig
    (Endpoint übersetzt in 404), ``ShareExpiredError`` bei Ablauf/Revoke
    (Endpoint übersetzt in 410 Gone).
    """
    now = now or datetime.utcnow()
    share = get_by_token(db, token)
    if share is None:
        raise ValueError("Unbekanntes Share-Token")
    if share.revoked_at is not None:
        raise ShareExpiredError("Share wurde widerrufen")
    if share.expires_at < now:
        raise ShareExpiredError("Share-Link ist abgelaufen")
    return share


def register_download(
    db: Session,
    share: MappeShare,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Erhöht ``download_count`` und aktualisiert die Zeitstempel.

    Wird NACH erfolgreichem Token-Check und VOR dem Streamen des ZIPs
    aufgerufen — wenn die ZIP-Erstellung scheitert, ist der Zähler trotzdem
    hochgesetzt; das ist akzeptabel, da der Zugriff nachweislich stattfand.
    """
    now = now or datetime.utcnow()
    share.download_count = (share.download_count or 0) + 1
    share.downloaded_at_last = now
    if share.downloaded_at_first is None:
        share.downloaded_at_first = now
    db.commit()
    db.refresh(share)
    return share


def revoke(
    db: Session,
    share: MappeShare,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Sofortiges Widerrufen — der Public-Endpoint liefert ab dann 410."""
    if share.revoked_at is None:
        share.revoked_at = now or datetime.utcnow()
        db.commit()
        db.refresh(share)
    return share


def list_shares_for_org(db: Session, org_id: int) -> list[MappeShare]:
    """Alle Shares einer Org, neueste zuerst (für UI-Liste)."""
    return (
        db.query(MappeShare)
        .filter(MappeShare.org_id == org_id)
        .order_by(MappeShare.created_at.desc())
        .all()
    )


def derive_status(share: MappeShare, *, now: datetime | None = None) -> str:
    """Status für die UI ableiten: ``revoked`` | ``expired`` |
    ``downloaded`` | ``active``. Erst Revoke/Expiry prüfen, dann ob bereits
    geöffnet wurde — sonst würde ein widerrufener, aber bereits einmal
    geöffneter Link fälschlich als „aktiv heruntergeladen" gezeigt.
    """
    now = now or datetime.utcnow()
    if share.revoked_at is not None:
        return "revoked"
    if share.expires_at < now:
        return "expired"
    if (share.download_count or 0) > 0:
        return "downloaded"
    return "active"


class ShareExpiredError(Exception):
    """Token ist abgelaufen oder widerrufen — Endpoint mappt auf 410 Gone."""
