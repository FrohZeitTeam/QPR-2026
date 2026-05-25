"""Repository für Multi-Org-Mitgliedschaften (#19)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.user_org_membership import UserOrgMembership


def list_for_user(db: Session, user_id: int) -> list[UserOrgMembership]:
    return (
        db.query(UserOrgMembership)
        .filter(UserOrgMembership.user_id == user_id)
        .order_by(UserOrgMembership.is_primary.desc(), UserOrgMembership.org_id.asc())
        .all()
    )


def get(db: Session, user_id: int, org_id: int) -> UserOrgMembership | None:
    return (
        db.query(UserOrgMembership)
        .filter(
            UserOrgMembership.user_id == user_id,
            UserOrgMembership.org_id == org_id,
        )
        .first()
    )


def create(
    db: Session,
    *,
    user_id: int,
    org_id: int,
    role: str,
    is_primary: bool = False,
) -> UserOrgMembership:
    """Legt eine Mitgliedschaft an (idempotent: vorhandene wird zurückgegeben,
    Rolle ggf. aktualisiert)."""
    existing = get(db, user_id, org_id)
    if existing is not None:
        if existing.role != role:
            existing.role = role
            db.flush()
        return existing
    m = UserOrgMembership(
        user_id=user_id, org_id=org_id, role=role, is_primary=is_primary
    )
    db.add(m)
    db.flush()
    return m
