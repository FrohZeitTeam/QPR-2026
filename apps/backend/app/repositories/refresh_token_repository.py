from datetime import datetime

from sqlalchemy import update
from sqlalchemy.exc import OperationalError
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
    """Atomarer „Rotation-Claim" via SELECT ... FOR UPDATE.

    Pattern (Issue #225):
    1. SELECT FOR UPDATE auf die refresh_tokens-Zeile mit passendem Hash —
       sperrt die Row exklusiv bis Commit/Rollback.
    2. Prüfe revoked_at IS NULL. Wenn schon revoked → None (Aufrufer mappt
       auf 401 "Token wurde bereits verwendet — Session gesperrt").
    3. Setze revoked_at = now() und committe → Row wird freigegeben.

    Damit kann selbst bei zwei gleichzeitigen /auth/refresh-Calls mit
    demselben Token nur genau EIN Worker den Claim gewinnen; der andere
    sieht revoked_at != NULL und bekommt None zurück. KEIN Per-Worker-
    State (kein In-Memory-Lock), die Serialisierung passiert in der DB.

    Race-Sicherheit:
    - Postgres: ``SELECT ... FOR UPDATE`` blockiert konkurrierende Sperr-
      Anforderungen bis die haltende Transaktion committet. Der Verlierer
      liest den schon revokten Zustand und gibt None zurück.
    - SQLite (Tests): kennt kein FOR UPDATE; ``with_for_update()`` wird
      stillschweigend ignoriert. Da SQLite ohnehin Writes serialisiert
      und unsere TestingSession StaticPool+single-connection nutzt, ist
      das Verhalten äquivalent.
    """
    now = datetime.utcnow()
    try:
        # Step 1: SELECT ... FOR UPDATE — sperrt die Zeile exklusiv auf
        # Postgres (no-op auf SQLite, dort serialisiert BEGIN IMMEDIATE).
        row = (
            db.query(RefreshToken)
            .filter(RefreshToken.token_hash == token_hash)
            .with_for_update()
            .one_or_none()
        )

        if row is None:
            # Step 2a: unbekannter Hash → kein Claim. Aufrufer differenziert
            # zwischen Reuse (Zeile existiert revokt) und unbekannt.
            db.commit()  # Sperre/Transaktion sauber schließen.
            return None

        if row.revoked_at is not None:
            # Step 2b: schon revoked → Race verloren bzw. Replay. Aufrufer
            # mappt auf 401 "Token wurde bereits verwendet — Session gesperrt".
            db.commit()
            return None

        # Step 3: konditionales UPDATE als finalen Claim. Auf Postgres ist
        # das wegen FOR UPDATE schon konkurrenzfrei; auf SQLite (WAL,
        # mehrere Connections) garantiert das WHERE revoked_at IS NULL,
        # dass nur EIN Thread rowcount==1 sieht — selbst wenn zwei Reader
        # die Zeile noch unrevoked gesehen haben.
        stmt = (
            update(RefreshToken)
            .where(
                RefreshToken.id == row.id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
            .execution_options(synchronize_session=False)
        )
        result = db.execute(stmt)
        db.commit()
        if result.rowcount != 1:
            # Anderer Thread war schneller mit dem UPDATE.
            return None
        db.refresh(row)
        return row
    except OperationalError:
        # SQLite kann unter Last "database is locked" werfen — semantisch
        # gleichbedeutend mit "anderer Worker hält den Claim".
        db.rollback()
        return None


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
