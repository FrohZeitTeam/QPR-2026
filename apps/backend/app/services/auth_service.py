"""Auth-Workflow: login, refresh, logout, sessions.

B2B-Variante: kein offenes Register (Onboarding läuft über org_service).
Reuse-Detection / Refresh-Rotation / Lockout identisch zu famora.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token_value,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.settings import settings
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories import audit_repository
from app.repositories.refresh_token_repository import (
    claim_and_revoke_refresh_session,
    create_refresh_session,
    get_refresh_session_by_hash,
    list_user_refresh_sessions,
    revoke_family,
    revoke_refresh_session,
)
from app.repositories.user_repository import (
    get_user_by_email_global,
    get_user_by_id,
)
from app.services import password_policy


def _device_label(device_name: str | None, user_agent: str | None) -> str | None:
    if device_name and device_name.strip():
        return device_name.strip()[:120]
    if user_agent and user_agent.strip():
        return user_agent.strip()[:120]
    return None


def _serialize_session(session: RefreshToken, current_hash: str | None) -> dict:
    return {
        "id": session.id,
        "device_label": session.device_label,
        "user_agent": session.user_agent,
        "ip_address": session.ip_address,
        "created_at": session.created_at,
        "last_used_at": session.last_used_at,
        "expires_at": session.expires_at,
        "revoked_at": session.revoked_at,
        "is_current": session.token_hash == current_hash,
    }


def _new_family_id() -> str:
    """24-Byte zufällige Family-ID (~32 chars urlsafe). Wird beim Initial-
    Login einer Session ausgestellt und bei jeder Rotation weitergegeben."""
    return secrets.token_urlsafe(24)


def _issue_session(
    db: Session,
    *,
    user: User,
    user_agent: str | None,
    ip_address: str | None,
    device_name: str | None,
    family_id: str | None = None,
) -> tuple[str, str]:
    access_token = create_access_token(user.id, user.org_id, user.role)
    refresh_token = create_refresh_token_value()
    expires_at = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
    create_refresh_session(
        db,
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        family_id=family_id or _new_family_id(),
        expires_at=expires_at,
        device_label=_device_label(device_name, user_agent),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return access_token, refresh_token


_GENERIC_LOGIN_FAIL = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Falsche E-Mail oder falsches Passwort",
)


def _register_failed_login(
    db: Session,
    user: User,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Inkrement, ggf. Lockout setzen + Audit-Eintrag."""
    user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
    locked = user.failed_login_attempts >= settings.login_max_failed_attempts
    if locked:
        user.locked_until = datetime.utcnow() + timedelta(
            minutes=settings.login_lockout_minutes
        )
    db.add(user)
    db.commit()
    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.login_failed",
        entity_type="user",
        entity_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"attempts": user.failed_login_attempts, "locked": locked},
    )


def _reset_failed_login(db: Session, user: User) -> None:
    if user.failed_login_attempts or user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
        db.add(user)
        db.commit()


def login_user(
    db: Session,
    *,
    email: str,
    password: str,
    user_agent: str | None,
    ip_address: str | None,
    device_name: str | None,
) -> dict:
    # Login löst die org global auf — beim Pilot hat eine E-Mail genau eine Org.
    user = get_user_by_email_global(db, email)

    if user is None:
        raise _GENERIC_LOGIN_FAIL

    if user.deleted_at is not None:
        raise _GENERIC_LOGIN_FAIL

    # Lockout-Check BEVOR Passwort-Verifizierung: ein gesperrtes Konto gibt 423,
    # unabhängig davon ob das Passwort korrekt wäre. Das ist kein Enumeration-
    # Leak, weil der Account erst nach N Fehlversuchen gesperrt wird — ein
    # Angreifer weiß in diesem Moment bereits dass der Account existiert.
    if user.locked_until is not None and user.locked_until > datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=(
                "Konto vorübergehend gesperrt nach zu vielen Fehlversuchen. "
                f"Bitte in {settings.login_lockout_minutes} Minuten erneut "
                "versuchen."
            ),
        )

    # Reines Google-Konto (kein Passwort gesetzt) → Passwort-Login nicht möglich.
    if not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Dieses Konto wurde mit Google angelegt. Bitte über „Mit Google "
                "anmelden“ einloggen oder per „Passwort vergessen“ ein Passwort setzen."
            ),
        )

    if not verify_password(password, user.password_hash):
        _register_failed_login(db, user, ip_address=ip_address, user_agent=user_agent)
        raise _GENERIC_LOGIN_FAIL
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User ist inaktiv",
        )

    _reset_failed_login(db, user)
    access_token, refresh_token = _issue_session(
        db,
        user=user,
        user_agent=user_agent,
        ip_address=ip_address,
        device_name=device_name,
    )
    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.login",
        entity_type="user",
        entity_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return {
        "user": user,
        "access_token": access_token,
        "refresh_token": refresh_token,
    }


def login_with_google(
    db: Session,
    *,
    identity: dict,
    user_agent: str | None,
    ip_address: str | None,
    device_name: str | None,
) -> dict:
    """Login per verifiziertem Google-ID-Token.

    `identity` stammt aus google_auth_service (E-Mail bereits von Google bestätigt).
    Existiert kein Konto → {"needs_onboarding": True} (Registrierung über Org-Onboarding).
    Existiert eines → Session ausstellen; verknüpft google_sub bei Erstanmeldung
    (Account-Linking für Bestands-Passwortkonten mit gleicher, bestätigter E-Mail).
    """
    email = identity["email"]
    user = get_user_by_email_global(db, email)
    if user is None:
        return {"needs_onboarding": True, "identity": identity}
    if user.deleted_at is not None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Konto ist deaktiviert.")

    # google_sub bei Erstanmeldung verknüpfen; E-Mail gilt durch Google als bestätigt.
    changed = False
    if not user.google_sub and identity.get("sub"):
        user.google_sub = identity["sub"]
        changed = True
    if user.verified_email_at is None:
        user.verified_email_at = datetime.utcnow()
        changed = True
    if user.failed_login_attempts or user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
        changed = True
    if changed:
        db.add(user)
        db.commit()

    access_token, refresh_token = _issue_session(
        db, user=user, user_agent=user_agent, ip_address=ip_address, device_name=device_name
    )
    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.login",
        entity_type="user",
        entity_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"provider": "google"},
    )
    return {
        "user": user,
        "access_token": access_token,
        "refresh_token": refresh_token,
    }


def refresh_login(
    db: Session,
    *,
    refresh_token: str,
    user_agent: str | None,
    ip_address: str | None,
    device_name: str | None,
) -> dict:
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kein Refresh-Token",
        )

    token_hash = hash_refresh_token(refresh_token)

    # Atomarer Rotation-Claim: revoked die Session nur, wenn sie noch aktiv
    # war. Verhindert race-bedingte Doppel-Rotationen in derselben Family
    # (zwei parallele /auth/refresh-Calls mit demselben Token → genau einer
    # gewinnt, der Verlierer geht in die Reuse-Detection unten).
    session = claim_and_revoke_refresh_session(db, token_hash)

    if session is None:
        # Entweder unbekannter Token oder bereits revoked. Per SELECT
        # unterscheiden, ob es eine bekannte (revokte) Zeile gibt — dann ist
        # es Reuse (entweder echter Token-Diebstahl oder verlorener
        # Rotations-Race) und die ganze Family wird widerrufen.
        existing = get_refresh_session_by_hash(db, token_hash)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh-Token ungültig oder widerrufen",
            )

        revoked_count = revoke_family(db, existing.family_id)
        reuse_user = get_user_by_id(db, existing.user_id)
        audit_repository.append(
            db,
            user_id=existing.user_id,
            org_id=reuse_user.org_id if reuse_user else None,
            action="user.refresh_reuse_detected",
            entity_type="user",
            entity_id=existing.user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            payload={
                "family_id": existing.family_id,
                "revoked_sessions": revoked_count,
                "reused_session_id": existing.id,
            },
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Verdacht auf kompromittierte Session — bitte neu einloggen. "
                "Alle anderen Sessions wurden vorsorglich beendet."
            ),
        )

    if session.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh-Token abgelaufen",
        )

    user = get_user_by_id(db, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User nicht mehr verfügbar oder inaktiv",
        )

    # Alte Session wurde bereits in claim_and_revoke_refresh_session
    # atomar revoked. Neue Session mit derselben family_id ausstellen,
    # damit eine spätere Reuse-Detection alle Nachfolger findet.
    access_token, new_refresh_token = _issue_session(
        db,
        user=user,
        user_agent=user_agent,
        ip_address=ip_address,
        device_name=device_name,
        family_id=session.family_id,
    )
    return {
        "user": user,
        "access_token": access_token,
        "refresh_token": new_refresh_token,
    }


def logout_user(
    db: Session,
    *,
    refresh_token: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    if not refresh_token:
        return
    session = get_refresh_session_by_hash(db, hash_refresh_token(refresh_token))
    if session is not None and session.revoked_at is None:
        revoke_refresh_session(db, session)
        audit_repository.append(
            db,
            user_id=session.user_id,
            action="user.logout",
            entity_type="user",
            entity_id=session.user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )


def list_sessions_for_user(
    db: Session, *, user_id: int, current_refresh_token: str | None
) -> list[dict]:
    current_hash = (
        hash_refresh_token(current_refresh_token) if current_refresh_token else None
    )
    sessions = list_user_refresh_sessions(db, user_id)
    return [_serialize_session(s, current_hash) for s in sessions]


def revoke_session(db: Session, *, user_id: int, session_id: int) -> None:
    sessions = list_user_refresh_sessions(db, user_id)
    for s in sessions:
        if s.id == session_id:
            if s.revoked_at is None:
                revoke_refresh_session(db, s)
            return
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Session nicht gefunden",
    )
