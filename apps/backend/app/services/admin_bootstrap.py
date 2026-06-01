"""Admin-Whitelist-Bootstrap fuer R&D-Team.

Hintergrund
-----------
``users.role`` (inhaber|qmb|pflegekraft) ist die ORG-Rolle und gilt fuer JEDEN
Kunden. Der Admin-Bereich (/api/admin/research, kuenftig weitere) soll aber NUR
einer kleinen Whitelist von R&D-Mitarbeitern offen stehen.

Das Flag ``users.is_admin`` wird ausschliesslich serverseitig gesetzt — es gibt
keine API, die das aussen aktivieren kann. Beim App-Start liest ``main.py`` die
kommaseparierte ENV ``ADMIN_EMAILS`` (Settings: ``admin_emails``) und ruft
``ensure_admin_users()`` auf.

Idempotent
----------
Wir setzen ``is_admin=True`` nur, wenn er noch False ist — kein UPDATE-Spam und
keine ``updated_at``-Bumps fuer Nicht-Aenderungen. Mehrfach-Aufruf ist safe.

Wir entziehen das Flag bewusst NICHT, wenn ein User aus der ENV-Liste verschwindet
— das macht ein operatives Versehen (vergessene Mail in der Whitelist) nicht zu
einem Daten-Verlust. Down-Grade passiert manuell ueber den DB-Admin-Pfad.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.user import User

logger = logging.getLogger(__name__)


def _parse_emails(raw: str) -> list[str]:
    """Splittet kommaseparierte Mails, trimmt, lowercased, filtert leere."""
    if not raw:
        return []
    return [m.strip().lower() for m in raw.split(",") if m.strip()]


def ensure_admin_users(db: Session, *, admin_emails: str | None = None) -> int:
    """Setzt is_admin=True fuer jeden User in der Whitelist.

    Returns
    -------
    int
        Anzahl der User, deren Flag in diesem Aufruf neu gesetzt wurde.
    """
    raw = admin_emails if admin_emails is not None else settings.admin_emails
    emails = _parse_emails(raw)
    if not emails:
        return 0

    promoted = 0
    # Case-insensitive Match: User.email kann gemischte Casing-Varianten haben,
    # die Whitelist kommt typischerweise lower-case rein. Wir laden alle
    # Treffer einmal und vergleichen in Python.
    users = (
        db.query(User)
        .filter(User.is_active.is_(True))
        .all()
    )
    for user in users:
        if (user.email or "").lower() not in emails:
            continue
        if user.is_admin:
            continue
        user.is_admin = True
        db.add(user)
        promoted += 1
        logger.info(
            "admin_bootstrap_promoted",
            extra={"user_id": user.id, "email": user.email},
        )

    if promoted:
        db.commit()
    return promoted
