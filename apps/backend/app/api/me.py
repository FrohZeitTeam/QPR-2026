from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.repositories import audit_repository
from app.schemas.user import UserResponse, UserUpdateMe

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
