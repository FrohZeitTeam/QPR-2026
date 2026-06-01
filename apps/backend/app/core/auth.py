"""Auth-Dependencies für Endpoints.

Liest Access-Token aus Cookie oder Authorization-Header und liefert den
aktuellen User bzw. CurrentContext (User + org_id + role).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.core.settings import settings
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import get_user_by_id

# Tiers ohne EIGENES aktives Abo. Bei Ablauf/ohne Träger greift die 402-Sperre.
# 'standort' = Träger-Standort ohne Eigen-Abo (Freischaltung über parent, #100).
# 'free'     = nach Kündigung/Deaktivierung (billing_service._deactivate). MUSS hier
#              stehen, sonst gilt eine gekündigte Org fälschlich dauerhaft als bezahlt.
_FREE_TIERS = {"free", "pilot", "trial", "demo", "standort"}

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
        raise credentials_exception from None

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
        raise credentials_exception from None

    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User ist inaktiv"
        )

    # Token-Konsistenz prüfen — das Token bildet die HEIM-Org/-Rolle ab und muss mit
    # dem DB-Stand übereinstimmen (erzwingt Re-Login bei Heim-Org-/Rollenwechsel).
    if int(org_id_raw) != user.org_id or role_raw != user.role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token veraltet — bitte neu einloggen",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Aktive Org (#19): optionaler X-Org-Id-Header wählt einen anderen Mandanten.
    # Ohne Header → Heim-Org (unverändertes Verhalten). Mit Header → gegen die
    # Mitgliedschaften prüfen; fremde/nicht-zugewiesene Org → 404 (existenz-verbergend,
    # wie der übrige Tenant-Schutz). Rolle kommt aus der Mitgliedschaft der aktiven Org.
    org_id = user.org_id
    role = user.role
    requested = request.headers.get("x-org-id")
    if requested:
        try:
            requested_id = int(requested)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Ungültige X-Org-Id") from exc
        if requested_id != user.org_id:
            from app.repositories import membership_repository

            membership = membership_repository.get(db, user.id, requested_id)
            if membership is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Organisation nicht gefunden",
                )
            org_id = requested_id
            role = membership.role

    return CurrentContext(user=user, org_id=org_id, role=role)


def require_usable_org(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> CurrentContext:
    """Dependency: prüft ob die Org noch nutzbar ist (Trial aktiv ODER bezahltes Abo).

    Wirft 402 wenn der Demo-Zeitraum abgelaufen ist und kein bezahltes Abo vorliegt.
    Gibt bei Erfolg denselben CurrentContext zurück wie get_current_context.
    """
    from app.core import tiers
    from app.repositories.organization_repository import get_organization_by_id

    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organisation nicht gefunden")

    # Bezahltes Abo → immer nutzbar
    if org.subscription_tier not in _FREE_TIERS:
        return ctx

    # Standort eines Trägers (#100): freigeschaltet über das aktive Multi-Abo des
    # Trägers — auch ohne eigenes Abo/Trial.
    if org.parent_org_id is not None:
        parent = get_organization_by_id(db, org.parent_org_id)
        if parent is not None and tiers.is_paid_multi(parent.subscription_tier):
            return ctx

    # Kostenloser Tarif: Trial abgelaufen → 402
    if org.trial_ends_at is None or org.trial_ends_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Demo-Zeitraum abgelaufen — bitte schalten Sie Ihren Zugang frei.",
        )

    return ctx


def require_verified_email(
    ctx: CurrentContext = Depends(require_usable_org),
) -> CurrentContext:
    """Wie require_usable_org, zusätzlich: bestätigte E-Mail nötig (sanftes Gate).

    Schützt das Hochladen echter Daten von Pflegebedürftigen: ohne bestätigte
    E-Mail-Adresse → 403. Registrierung, Login und die Testphase bleiben offen.
    """
    if ctx.user.verified_email_at is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bitte bestätigen Sie zuerst Ihre E-Mail-Adresse, bevor Sie "
            "echte Daten von Pflegebedürftigen hochladen.",
        )
    return ctx


def require_admin(
    ctx: CurrentContext = Depends(get_current_context),
) -> CurrentContext:
    """Dependency: erlaubt nur User mit ``is_admin=True`` (R&D-Whitelist).

    Bewusst NICHT an die org-Rolle "inhaber" gekoppelt — der Admin-Bereich
    ist global (R&D-Team), nicht org-intern. Bootstrap der Whitelist passiert
    via ``settings.admin_emails`` (siehe ``services/admin_bootstrap.py``).
    """
    if not ctx.user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin-Berechtigung erforderlich",
        )
    return ctx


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
