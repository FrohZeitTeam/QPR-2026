"""Repository für PasswordResetToken."""

from datetime import datetime
from hashlib import sha256

from sqlalchemy.orm import Session

from app.models.password_reset_token import PasswordResetToken


def _hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def create_reset_token(
    db: Session,
    *,
    user_id: int,
    token: str,
    expires_at: datetime,
) -> PasswordResetToken:
    entry = PasswordResetToken(
        user_id=user_id,
        token_hash=_hash_token(token),
        expires_at=expires_at,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_reset_token_by_value(db: Session, token: str) -> PasswordResetToken | None:
    return (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == _hash_token(token))
        .one_or_none()
    )


def mark_used(db: Session, entry: PasswordResetToken) -> None:
    entry.used_at = datetime.utcnow()
    db.add(entry)
    db.commit()
