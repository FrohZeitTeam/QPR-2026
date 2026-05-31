"""Repository für Org-Branding (Issue #264).

Stellt schlanke Helpers über die `organizations`-Felder (logo_url,
primary_color, secondary_color, header_text, footer_text). Die eigentliche
Datei-Speicherung (PNG/JPG/SVG) übernimmt der branding_service.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.organization import Organization


_BRANDING_FIELDS = (
    "primary_color",
    "secondary_color",
    "header_text",
    "footer_text",
)


def get_branding(db: Session, org_id: int) -> Organization | None:
    return db.get(Organization, org_id)


def update_branding(
    db: Session,
    org: Organization,
    **kwargs,
) -> Organization:
    """Setzt die Branding-Felder (außer logo_url) auf der Org."""
    for field in _BRANDING_FIELDS:
        if field in kwargs:
            setattr(org, field, kwargs[field])
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


def set_logo_url(db: Session, org: Organization, logo_url: str | None) -> Organization:
    org.logo_url = logo_url
    db.add(org)
    db.commit()
    db.refresh(org)
    return org
