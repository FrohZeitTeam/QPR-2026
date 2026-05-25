from sqlalchemy.orm import Session

from app.models.user import User


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, org_id: int, email: str) -> User | None:
    """Org-scoped Email-Lookup (primärer Use-Case)."""
    return (
        db.query(User)
        .filter(User.org_id == org_id, User.email == email.lower())
        .one_or_none()
    )


def get_user_by_email_global(db: Session, email: str) -> User | None:
    """Globaler Email-Lookup — nur für Login, wenn org noch nicht bekannt.

    Beim Pilot: eine Person = ein Dienst. Falls mehrere Treffer existieren,
    wird der erste aktive User zurückgegeben.
    """
    user = (
        db.query(User)
        .filter(User.email == email.lower(), User.is_active.is_(True))
        .first()
    )
    if user is not None:
        return user
    # Fallback: auch inaktive/gesperrte User finden (für Lockout-Handling)
    return (
        db.query(User)
        .filter(User.email == email.lower())
        .first()
    )


def create_user(
    db: Session,
    *,
    org_id: int,
    email: str,
    password_hash: str | None,
    first_name: str,
    last_name: str,
    role: str,
    phone: str | None = None,
    auth_provider: str = "password",
    google_sub: str | None = None,
    verified_email_at=None,
) -> User:
    user = User(
        org_id=org_id,
        email=email.lower(),
        password_hash=password_hash,
        first_name=first_name,
        last_name=last_name,
        role=role,
        phone=phone,
        auth_provider=auth_provider,
        google_sub=google_sub,
        verified_email_at=verified_email_at,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    # Heim-Mitgliedschaft (#19): jeder User ist primäres Mitglied seiner Org.
    from app.repositories import membership_repository

    membership_repository.create(
        db, user_id=user.id, org_id=org_id, role=role, is_primary=True
    )
    db.commit()
    return user


def list_org_members(db: Session, org_id: int) -> list[User]:
    return (
        db.query(User)
        .filter(User.org_id == org_id)
        .order_by(User.created_at.asc())
        .all()
    )


def count_org_inhaber(db: Session, org_id: int) -> int:
    return (
        db.query(User)
        .filter(
            User.org_id == org_id,
            User.role == "inhaber",
            User.is_active.is_(True),
        )
        .count()
    )
