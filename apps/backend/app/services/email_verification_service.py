"""E-Mail-Verifikation — Token ausstellen + Bestätigungsmail senden, sowie bestätigen.

Sanftes Gate: Zugang & Testphase laufen ohne Bestätigung; erst der Upload echter
Patientendaten verlangt eine bestätigte E-Mail (siehe require_verified_email).
"""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.user import User
from app.repositories import email_verification_repository as repo
from app.services import email_service

logger = logging.getLogger("qpr")

VERIFICATION_TTL_HOURS = 72


def send_verification_email(db: Session, user: User) -> bool:
    """Stellt ein Einmal-Token aus und schickt die Bestätigungsmail. Idempotent
    aufrufbar (jeder Aufruf erzeugt ein neues, gültiges Token). Gibt zurück, ob
    die Mail tatsächlich versandt wurde (False, wenn SMTP/Base-URL fehlt)."""
    if user.verified_email_at is not None:
        return False
    base = (settings.frontend_base_url or "").rstrip("/")
    if not (settings.email_enabled and base):
        logger.info("email_verification_skipped_no_smtp", extra={"user_id": user.id})
        return False

    token = secrets.token_urlsafe(32)
    repo.create_verification_token(
        db,
        user_id=user.id,
        token=token,
        expires_at=datetime.utcnow() + timedelta(hours=VERIFICATION_TTL_HOURS),
    )
    verify_url = f"{base}/verify-email?token={token}"
    sent = email_service.send_email_verification(
        to=user.email,
        name=user.first_name or user.email,
        verify_url=verify_url,
        expires_hours=VERIFICATION_TTL_HOURS,
    )
    logger.info("email_verification_sent", extra={"user_id": user.id, "sent": sent})
    return sent


def confirm_token(db: Session, token: str) -> bool:
    """Bestätigt ein Token: setzt verified_email_at und markiert das Token genutzt.
    Gibt False bei unbekanntem/abgelaufenem/bereits genutztem Token."""
    entry = repo.get_verification_token_by_value(db, token)
    if entry is None or entry.used_at is not None or entry.expires_at < datetime.utcnow():
        return False
    user = db.get(User, entry.user_id)
    if user is None:
        return False
    if user.verified_email_at is None:
        user.verified_email_at = datetime.utcnow()
        db.add(user)
    repo.mark_used(db, entry)
    db.commit()
    logger.info("email_verified", extra={"user_id": user.id})
    return True
