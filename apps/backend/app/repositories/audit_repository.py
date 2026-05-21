from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def append(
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
) -> AuditLog:
    """Append-only Audit-Eintrag. Niemals UPDATE/DELETE auf dieser Tabelle."""
    entry = AuditLog(
        user_id=user_id,
        org_id=org_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload_json=payload,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
