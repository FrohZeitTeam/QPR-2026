"""E-Mail-Verifikation — Token ausstellen + Bestätigungsmail senden, sowie bestätigen.

Sanftes Gate: Zugang & Testphase laufen ohne Bestätigung; erst der Upload echter
Patientendaten verlangt eine bestätigte E-Mail (siehe require_verified_email).

SMTP-Versand ist vom DB-Schritt getrennt: ``prepare_verification_email`` legt das
Token an und liefert die Versandparameter, die der Endpoint in FastAPIs
``BackgroundTasks`` einreiht. So blockiert der bis zu 15s laufende smtplib-Call
den Worker nicht. ``send_verification_email`` bleibt als Convenience-Wrapper
(sync) für Pfade ohne Request-Kontext erhalten.
"""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.user import User
from app.repositories import email_verification_repository as repo
from app.services import email_service

logger = logging.getLogger("qpr")

VERIFICATION_TTL_HOURS = 72


def prepare_verification_email(db: Session, user: User) -> dict | None:
    """Erzeugt das Verifikations-Token und gibt die Mail-Parameter zurück.

    Returns ``None``, wenn der User bereits verifiziert ist oder SMTP/Base-URL
    nicht konfiguriert sind. Bei Erfolg: ``{to, name, verify_url, expires_hours}``
    — bereit, um an ``email_service.send_email_verification`` weitergegeben zu
    werden (z.B. via ``BackgroundTasks.add_task``).
    """
    if user.verified_email_at is not None:
        return None
    base = (settings.frontend_base_url or "").rstrip("/")
    if not (settings.email_enabled and base):
        logger.info("email_verification_skipped_no_smtp", extra={"user_id": user.id})
        return None

    token = secrets.token_urlsafe(32)
    repo.create_verification_token(
        db,
        user_id=user.id,
        token=token,
        expires_at=datetime.utcnow() + timedelta(hours=VERIFICATION_TTL_HOURS),
    )
    verify_url = f"{base}/verify-email?token={token}"
    logger.info("email_verification_prepared", extra={"user_id": user.id})
    return {
        "to": user.email,
        "name": user.first_name or user.email,
        "verify_url": verify_url,
        "expires_hours": VERIFICATION_TTL_HOURS,
    }


def schedule_verification_email(
    db: Session, user: User, background_tasks: BackgroundTasks
) -> bool:
    """Legt das Token an und reiht den SMTP-Versand in BackgroundTasks ein.

    Gibt ``True`` zurück, wenn der Versand geplant wurde (Token erzeugt),
    sonst ``False`` (bereits verifiziert / kein SMTP).
    """
    params = prepare_verification_email(db, user)
    if params is None:
        return False
    background_tasks.add_task(email_service.send_email_verification, **params)
    return True


def send_verification_email(db: Session, user: User) -> bool:
    """Synchroner Versand (Legacy/Fallback ohne Request-Kontext).

    Stellt ein Einmal-Token aus und schickt die Bestätigungsmail. Gibt zurück,
    ob die Mail tatsächlich versandt wurde. NEU: API-Endpoints verwenden
    stattdessen ``schedule_verification_email`` (BackgroundTasks)."""
    params = prepare_verification_email(db, user)
    if params is None:
        return False
    sent = email_service.send_email_verification(**params)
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
