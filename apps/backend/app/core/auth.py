"""Auth-Dependencies für Endpoints.

Liest Access-Token aus Cookie oder Authorization-Header und liefert den
aktuellen User bzw. CurrentContext (User + org_id + role).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.core.settings import settings
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import get_user_by_id

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


@dataclass
class CurrentContext:
    user: User
    org_id: int
    role: str


def _extract_access_token(request: Request, bearer_token: str | None) -> str | None:
    if bearer_token:
        return bearer_token
    return request.cookies.get(settings.access_cookie_name)


def get_current_user(
    request: Request,
    bearer_token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Ungültiger oder abgelaufener Token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = _extract_access_token(request, bearer_token)
    if token is None:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
        user_id_raw = payload.get("sub")
        if user_id_raw is None:
            raise credentials_exception

        user = get_user_by_id(db, int(user_id_raw))
    except (JWTError, ValueError):
        raise credentials_exception

    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User ist inaktiv"
        )
    return user


def get_current_context(
    request: Request,
    bearer_token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> CurrentContext:
    """Dekodiert Token, lädt User, prüft org/role-Konsistenz."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Ungültiger oder abgelaufener Token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = _extract_access_token(request, bearer_token)
    if token is None:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
        user_id_raw = payload.get("sub")
        org_id_raw = payload.get("org")
        role_raw = payload.get("role")
        if user_id_raw is None or org_id_raw is None or role_raw is None:
            raise credentials_exception

        user = get_user_by_id(db, int(user_id_raw))
    except (JWTError, ValueError):
        raise credentials_exception

    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User ist inaktiv"
        )

    # Token-Konsistenz prüfen — org und role müssen mit dem DB-Stand übereinstimmen.
    # Falls ein User die Org wechselt oder seine Rolle geändert wird, wird der
    # alte Token sofort ungültig (erzwingt Re-Login).
    if int(org_id_raw) != user.org_id or role_raw != user.role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token veraltet — bitte neu einloggen",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentContext(user=user, org_id=user.org_id, role=user.role)


def require_role(*roles: str) -> Callable:
    """Dependency-Factory: gibt eine Dependency zurück, die 403 wirft wenn
    ctx.role nicht in roles.

    Verwendung:
        @router.get("/admin", dependencies=[Depends(require_role("inhaber"))])
    oder als Parameter:
        current_ctx: CurrentContext = Depends(require_role("inhaber", "qmb"))
    """

    def _dependency(
        ctx: CurrentContext = Depends(get_current_context),
    ) -> CurrentContext:
        if ctx.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Zugriff verweigert — benötigte Rolle(n): {', '.join(roles)}",
            )
        return ctx

    return _dependency
