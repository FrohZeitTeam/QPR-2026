from datetime import datetime

from sqlalchemy.orm import Session, selectinload

from app.models.organization import Organization


def get_organization_by_id(db: Session, org_id: int) -> Organization | None:
    return db.get(Organization, org_id)


def get_organization_with_staff(db: Session, org_id: int) -> Organization | None:
    """Wie get_organization_by_id, lädt aber zusätzlich den Personalstamm eager.

    Nur an Stellen verwenden, die staff_members WIRKLICH brauchen
    (z. B. document_generator._build_context). Default-Load ohne staff verhindert
    eine Zweit-Query auf jeder Org-Ladung (häufige Endpunkte brauchen staff nicht).
    """
    return (
        db.query(Organization)
        .options(selectinload(Organization.staff_members))
        .filter(Organization.id == org_id)
        .first()
    )


def create_organization(
    db: Session,
    *,
    name: str,
    pruefteil: str,
    ik_number: str | None = None,
    street: str | None = None,
    postal_code: str | None = None,
    city: str | None = None,
    country: str = "DE",
    contact_email: str | None = None,
    subscription_tier: str = "pilot",
    trial_ends_at: datetime | None = None,
    parent_org_id: int | None = None,
) -> Organization:
    org = Organization(
        name=name,
        pruefteil=pruefteil,
        ik_number=ik_number,
        street=street,
        postal_code=postal_code,
        city=city,
        country=country,
        contact_email=contact_email,
        subscription_tier=subscription_tier,
        trial_ends_at=trial_ends_at,
        parent_org_id=parent_org_id,
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


_ORG_SIMPLE_FIELDS = (
    "name", "pruefteil", "ik_number", "street", "postal_code", "city",
    "country", "contact_email",
    # Erweiterte Stammdaten
    "legal_name", "rechtsform", "ust_id", "register_no", "manager_name",
    "dsb_name", "dsb_contact", "leitung_name", "leitung_qualifikation",
    "phone", "website", "billing_email", "billing_address",
    # Funktionsträger & Versorgungsprofil
    "traeger_name", "leitung_mobil", "stellv_leitung_name",
    "stellv_leitung_qualifikation", "hygiene_beauftragter", "qmb_name",
    "versorgungsgebiet", "leistungsspektrum", "pflegesoftware",
    # Leistungsspektrum-Flags (Spezialaspekte)
    "offers_aki", "offers_phkp",
)


def update_organization(
    db: Session,
    org: Organization,
    **kwargs,
) -> Organization:
    for field in _ORG_SIMPLE_FIELDS:
        if field in kwargs and kwargs[field] is not None:
            setattr(org, field, kwargs[field])
    db.add(org)
    db.commit()
    db.refresh(org)
    return org
