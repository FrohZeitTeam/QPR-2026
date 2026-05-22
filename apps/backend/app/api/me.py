from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.repositories import audit_repository
from app.repositories.refresh_token_repository import revoke_all_refresh_sessions_for_user
from app.schemas.user import UserResponse, UserUpdateMe
from app.services import password_policy

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("", response_model=UserResponse)
def get_me(ctx: CurrentContext = Depends(get_current_context)):
    return ctx.user


@router.patch("", response_model=UserResponse)
def update_me(
    payload: UserUpdateMe,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    user = ctx.user
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.first_name is not None:
        user.first_name = payload.first_name
    if payload.last_name is not None:
        user.last_name = payload.last_name
    db.add(user)
    db.commit()
    db.refresh(user)

    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.update_profile",
        entity_type="user",
        entity_id=user.id,
    )
    return user


# ── Passwort ändern (eingeloggt) ──────────────────────────────────────────────

class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=10, max_length=128)


@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    payload: ChangePasswordRequest,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Ändert das Passwort des eingeloggten Users.

    - Verifiziert das aktuelle Passwort.
    - Prüft Policy für das neue Passwort.
    - Revokiert alle Refresh-Sessions (Security-Logout).
    - Audit-Eintrag user.password_change.
    """
    user = ctx.user

    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Aktuelles Passwort ist falsch",
        )

    password_policy.validate(payload.new_password)

    user.password_hash = hash_password(payload.new_password)
    db.add(user)
    db.commit()

    revoke_all_refresh_sessions_for_user(db, user.id)

    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.password_change",
        entity_type="user",
        entity_id=user.id,
    )
    return {"ok": True}
