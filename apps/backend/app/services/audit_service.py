"""Audit-Service. Dünner Wrapper über das audit_repository — extra Layer,
falls wir später z. B. Hashing der payloads oder asynchrones Schreiben
ergänzen wollen, ohne die Aufrufer anzufassen.
"""

from sqlalchemy.orm import Session

from app.repositories import audit_repository


def log(
    db: Session,
    *,
    user_id: int | None,
    action: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    payload: dict | None = None,
    org_id: int | None = None,
) -> None:
    audit_repository.append(
        db,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload=payload,
        org_id=org_id,
    )
