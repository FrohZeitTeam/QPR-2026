from datetime import datetime

from sqlalchemy import update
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


def claim_and_revoke_refresh_session(
    db: Session, token_hash: str
) -> RefreshToken | None:
    """Atomarer „Rotation-Claim": revoked die Session NUR, wenn sie noch
    aktiv (revoked_at IS NULL) ist — in einem einzigen UPDATE-Roundtrip.

    Liefert die (jetzt revokte) Session zurück, wenn der Aufrufer den Race
    gewonnen hat. Liefert None, wenn die Zeile nicht existiert ODER bereits
    revoked war — in beiden Fällen darf der Aufrufer KEINE neue Session
    ausgeben. Reuse-Detection (Family-Revoke) unterscheidet anschließend per
    SELECT, ob die Zeile existiert (→ Reuse) oder nicht (→ unbekannter Hash).

    Race-Sicherheit:
    - Postgres: das WHERE revoked_at IS NULL macht das UPDATE konkurrenzfrei,
      genau eine konkurrierende Transaktion bekommt rowcount==1, die andere 0.
    - SQLite: ohnehin serialisiertes Schreiben, gleiches Verhalten.
    Damit kann nie ein zweiter gültiger Refresh-Branch in derselben Family
    entstehen, selbst bei zwei parallelen /auth/refresh-Calls.
    """
    now = datetime.utcnow()
    stmt = (
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
        .execution_options(synchronize_session=False)
    )
    result = db.execute(stmt)
    db.commit()
    if result.rowcount != 1:
        return None
    # Wir haben den Claim — Session-Objekt für Family/User-Kontext nachladen.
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
