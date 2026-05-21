from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.rate_limit import limiter
from app.core.settings import settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    SessionResponse,
)
from app.schemas.user import UserResponse
from app.services.auth_service import (
    list_sessions_for_user,
    login_user,
    logout_user,
    refresh_login,
    revoke_session,
)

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
