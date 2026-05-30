import logging
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.rate_limit import limiter
from app.core.security import hash_password
from app.core.settings import settings
from app.db.session import get_db
from app.models.user import User
from app.repositories.password_reset_repository import (
    create_reset_token,
    get_reset_token_by_value,
    mark_used,
)
from app.repositories.refresh_token_repository import revoke_all_refresh_sessions_for_user
from app.repositories.user_repository import get_user_by_email_global
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    SessionResponse,
    VerifyEmailRequest,
)
from app.schemas.user import UserResponse
from app.services import password_policy
from app.services.auth_service import (
    list_sessions_for_user,
    login_user,
    login_with_google,
    logout_user,
    refresh_login,
    revoke_session,
)

_logger = logging.getLogger("app.auth")

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    domain = settings.cookie_domain or None
    response.set_cookie(
        key=settings.access_cookie_name,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/",
        domain=domain,
    )


def _clear_cookies(response: Response) -> None:
    domain = settings.cookie_domain or None
    response.delete_cookie(settings.access_cookie_name, path="/", domain=domain)
    response.delete_cookie(settings.refresh_cookie_name, path="/", domain=domain)


def _req_meta(request: Request) -> tuple[str | None, str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    device = request.headers.get("x-device-name")
    return ua, ip, device


@router.post("/login", response_model=AuthResponse)
@limiter.limit(settings.login_rate_limit)
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    ua, ip, device = _req_meta(request)
    result = login_user(
        db,
        email=payload.email,
        password=payload.password,
        user_agent=ua,
        ip_address=ip,
        device_name=device,
    )
    _set_cookies(response, result["access_token"], result["refresh_token"])
    return {"user": result["user"]}


class GoogleAuthRequest(BaseModel):
    credential: str = Field(min_length=1, description="Google ID-Token (GIS)")


@router.post("/google")
@limiter.limit(settings.login_rate_limit)
def google_auth(
    request: Request,
    payload: GoogleAuthRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Login per „Mit Google anmelden" (Identity Services, ID-Token-Flow).

    Verifiziert das ID-Token serverseitig. Existiert ein Konto → Session-Cookies
    + {user}. Existiert keines → 200 {needs_onboarding: true, identity} (das
    Frontend führt dann durch die Org-Registrierung mit Google).
    """
    from app.services import google_auth_service

    ua, ip, device = _req_meta(request)
    claims = google_auth_service.verify_id_token(payload.credential)
    identity = google_auth_service.identity_from_claims(claims)
    result = login_with_google(
        db, identity=identity, user_agent=ua, ip_address=ip, device_name=device,
    )
    if result.get("needs_onboarding"):
        return {
            "needs_onboarding": True,
            "email": identity["email"],
            "first_name": identity["first_name"],
            "last_name": identity["last_name"],
        }
    _set_cookies(response, result["access_token"], result["refresh_token"])
    return {"user": UserResponse.model_validate(result["user"])}


@router.post("/refresh", response_model=AuthResponse)
@limiter.limit("20/minute")
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ua, ip, device = _req_meta(request)
    refresh_token = request.cookies.get(settings.refresh_cookie_name) or ""
    result = refresh_login(
        db,
        refresh_token=refresh_token,
        user_agent=ua,
        ip_address=ip,
        device_name=device,
    )
    _set_cookies(response, result["access_token"], result["refresh_token"])
    return {"user": result["user"]}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ua, ip, _ = _req_meta(request)
    logout_user(
        db,
        refresh_token=request.cookies.get(settings.refresh_cookie_name),
        ip_address=ip,
        user_agent=ua,
    )
    _clear_cookies(response)
    return {"ok": True}


@router.get("/me", response_model=UserResponse)
def auth_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/sessions", response_model=list[SessionResponse])
def my_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_sessions_for_user(
        db,
        user_id=current_user.id,
        current_refresh_token=request.cookies.get(settings.refresh_cookie_name),
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_my_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    revoke_session(db, user_id=current_user.id, session_id=session_id)
    return None


# ── Passwort-Reset (Forgot / Reset) ──────────────────────────────────────────

_RESET_TOKEN_EXPIRE_MINUTES = 30


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=10, max_length=128)


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(
    request: Request,
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Erzeugt einen Passwort-Reset-Token und versendet den Reset-Link per Mail.

    Immer 200 (keine E-Mail-Enumeration). Ist SMTP nicht konfiguriert, wird der
    Token nur geloggt (Dev-Fallback). Rate-Limit: 5/Minute.

    SMTP-Versand läuft in BackgroundTasks — die Response wartet nicht auf den
    (potenziell 15s blockierenden) smtplib-Roundtrip. send_email schluckt Fehler
    bereits intern, ein Hintergrund-Versand ist daher gefahrlos.
    """
    user = get_user_by_email_global(db, str(payload.email))
    if user is not None and user.is_active and user.deleted_at is None:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(minutes=_RESET_TOKEN_EXPIRE_MINUTES)
        create_reset_token(db, user_id=user.id, token=token, expires_at=expires_at)

        base = settings.frontend_base_url.rstrip("/")
        reset_url = f"{base}/reset-password?token={token}"
        if settings.email_enabled and base:
            from app.services.email_service import send_password_reset
            background_tasks.add_task(
                send_password_reset,
                to=user.email,
                name=user.first_name or user.email,
                reset_url=reset_url,
                expires_minutes=_RESET_TOKEN_EXPIRE_MINUTES,
            )
        else:
            # Fallback (kein SMTP konfiguriert): Token loggen (Dev-Hilfe).
            _logger.warning(
                "password_reset_token_generated",
                extra={"user_id": user.id, "token": token, "expires_at": expires_at.isoformat()},
            )
    # Immer 200 — verhindert E-Mail-Enumeration
    return {"ok": True}


@router.post("/reset-password")
@limiter.limit("5/minute")
def reset_password(
    request: Request,
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    """Setzt das Passwort mit einem gültigen Reset-Token zurück.

    Validiert Token (nicht abgelaufen/genutzt), setzt neues Passwort,
    markiert Token als genutzt, revokiert alle Refresh-Sessions.
    Rate-Limit: 5/Minute.
    """
    entry = get_reset_token_by_value(db, payload.token)

    _invalid_exc = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Token ungültig, abgelaufen oder bereits verwendet",
    )

    if entry is None:
        raise _invalid_exc
    if entry.used_at is not None:
        raise _invalid_exc
    if entry.expires_at < datetime.utcnow():
        raise _invalid_exc

    password_policy.validate(payload.new_password)

    from app.repositories.user_repository import get_user_by_id
    user = get_user_by_id(db, entry.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise _invalid_exc

    user.password_hash = hash_password(payload.new_password)
    db.add(user)
    db.commit()

    mark_used(db, entry)
    revoke_all_refresh_sessions_for_user(db, user.id)

    return {"ok": True}


@router.post("/verify-email")
@limiter.limit("10/minute")
def verify_email(
    request: Request,
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
):
    """Bestätigt die E-Mail-Adresse anhand eines gültigen Einmal-Tokens.

    Öffentlich (das Token ist der Nachweis). Ungültig/abgelaufen/genutzt → 400.
    """
    from app.services import email_verification_service

    if not email_verification_service.confirm_token(db, payload.token):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bestätigungslink ungültig, abgelaufen oder bereits verwendet.",
        )
    return {"ok": True}
