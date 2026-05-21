from sqlalchemy.orm import Session

from app.models.organization import Organization


def get_organization_by_id(db: Session, org_id: int) -> Organization | None:
    return db.get(Organization, org_id)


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
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


def update_organization(
    db: Session,
    org: Organization,
    *,
    name: str | None = None,
    pruefteil: str | None = None,
    ik_number: str | None = None,
    street: str | None = None,
    postal_code: str | None = None,
    city: str | None = None,
    country: str | None = None,
    contact_email: str | None = None,
) -> Organization:
    if name is not None:
        org.name = name
    if pruefteil is not None:
        org.pruefteil = pruefteil
    if ik_number is not None:
        org.ik_number = ik_number
    if street is not None:
        org.street = street
    if postal_code is not None:
        org.postal_code = postal_code
    if city is not None:
        org.city = city
    if country is not None:
        org.country = country
    if contact_email is not None:
        org.contact_email = contact_email
    db.add(org)
    db.commit()
    db.refresh(org)
    return org
