"""Repository für OrgAgreement (AVV/AGB/Datenschutz-Annahme-Nachweise)."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.org_agreement import OrgAgreement


def get_latest_for(db: Session, org_id: int, doc_type: str) -> OrgAgreement | None:
    """Gibt die zuletzt angenommene Vereinbarung des gegebenen Typs zurück."""
    return (
        db.query(OrgAgreement)
        .filter(
            OrgAgreement.org_id == org_id,
            OrgAgreement.doc_type == doc_type,
        )
        .order_by(OrgAgreement.created_at.desc())
        .first()
    )


def list_for_org(db: Session, org_id: int) -> list[OrgAgreement]:
    """Alle Vereinbarungen der Organisation, neueste zuerst."""
    return (
        db.query(OrgAgreement)
        .filter(OrgAgreement.org_id == org_id)
        .order_by(OrgAgreement.created_at.desc())
        .all()
    )


def record(
    db: Session,
    *,
    org_id: int,
    doc_type: str,
    version: str,
    accepted_by_user_id: int,
    accepted_at: datetime | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrgAgreement:
    """Legt einen neuen Annahme-Eintrag an."""
    entry = OrgAgreement(
        org_id=org_id,
        doc_type=doc_type,
        version=version,
        accepted_at=accepted_at or datetime.utcnow(),
        accepted_by_user_id=accepted_by_user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
