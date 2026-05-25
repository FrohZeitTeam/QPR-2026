"""Repository für EmailVerificationToken (mirror PasswordResetToken)."""

from datetime import datetime
from hashlib import sha256

from sqlalchemy.orm import Session

from app.models.email_verification_token import EmailVerificationToken


def _hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def create_verification_token(
    db: Session,
    *,
    user_id: int,
    token: str,
    expires_at: datetime,
) -> EmailVerificationToken:
    entry = EmailVerificationToken(
        user_id=user_id,
        token_hash=_hash_token(token),
        expires_at=expires_at,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_verification_token_by_value(db: Session, token: str) -> EmailVerificationToken | None:
    return (
        db.query(EmailVerificationToken)
        .filter(EmailVerificationToken.token_hash == _hash_token(token))
        .one_or_none()
    )


def mark_used(db: Session, entry: EmailVerificationToken) -> None:
    entry.used_at = datetime.utcnow()
    db.add(entry)
    db.commit()
