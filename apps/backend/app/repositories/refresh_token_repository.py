from datetime import datetime

from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken


def create_refresh_session(
    db: Session,
    *,
    user_id: int,
    token_hash: str,
    expires_at: datetime,
    family_id: str,
    device_label: str | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> RefreshToken:
    rt = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        family_id=family_id,
        expires_at=expires_at,
        device_label=device_label,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.add(rt)
    db.commit()
    db.refresh(rt)
    return rt


def revoke_family(db: Session, family_id: str) -> int:
    """Widerruft ALLE Tokens einer Family (Reuse-Detection-Aktion)."""
    sessions = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .all()
    )
    now = datetime.utcnow()
    for s in sessions:
        s.revoked_at = now
    db.commit()
    return len(sessions)


def get_refresh_session_by_hash(db: Session, token_hash: str) -> RefreshToken | None:
    return (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .one_or_none()
    )


def list_user_refresh_sessions(db: Session, user_id: int) -> list[RefreshToken]:
    return (
        db.query(RefreshToken)
        .filter(RefreshToken.user_id == user_id)
        .order_by(RefreshToken.last_used_at.desc())
        .all()
    )


def revoke_refresh_session(db: Session, session: RefreshToken) -> None:
    session.revoked_at = datetime.utcnow()
    db.add(session)
    db.commit()


def revoke_all_refresh_sessions_for_user(db: Session, user_id: int) -> int:
    sessions = (
        db.query(RefreshToken)
        .filter(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .all()
    )
    now = datetime.utcnow()
    for s in sessions:
        s.revoked_at = now
    db.commit()
    return len(sessions)


def touch_refresh_session(db: Session, session: RefreshToken) -> None:
    session.last_used_at = datetime.utcnow()
    db.add(session)
    db.commit()
