"""API: Bestellungsurkunden-Generator (B5).

``GET /api/bestellungen/rollen`` — die kuratierte 8-Rollen-Allowlist fürs UI
(inkl. Quali-Hinweis für die Bestätigungs-Checkbox).
``POST /api/bestellungen`` — erzeugt die Urkunde für (staff_id, rolle), legt
sie im Mappen-Slot ``qb5.bestellungen_beauftragte`` ab und synct
``staff.functions`` + ``org_bestehende_rollen``-Fact.

Nur ``inhaber``: die Bestellung ist ein rechtsgestaltender Leitungsakt —
QMB können vorbereiten (Upload), aber nicht selbst bestellen.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.staff_member import StaffMember
from app.schemas.staff import CertificateResponse
from app.services import bestellung_cert_service

router = APIRouter(prefix="/api/bestellungen", tags=["bestellungen"])


class BestellungsRolleRead(BaseModel):
    key: str
    titel: str
    rechtsgrundlage: str
    aufgaben: list[str]
    pflicht_id: str
    quali_hinweis: str


class BestellungCreateRequest(BaseModel):
    """Bestellung anlegen — Quali-Check ist Warnung mit Bestätigungspflicht.

    ``quali_bestaetigt`` dokumentiert, dass die Leitung den rollenspezifischen
    Qualifikations-Hinweis gelesen und die Eignung geprüft hat (keine harte
    Sperre — keine Bevormundung, aber auch kein Ein-Klick ohne Prüfung).
    """

    staff_id: int = Field(gt=0)
    rolle: str = Field(max_length=40)
    quali_bestaetigt: bool

    @field_validator("rolle")
    @classmethod
    def _rolle_in_allowlist(cls, v: str) -> str:
        if v not in bestellung_cert_service.BESTELLUNGS_ROLLEN:
            raise ValueError(
                "Unbekannte Rolle — zulässig: "
                + ", ".join(sorted(bestellung_cert_service.BESTELLUNGS_ROLLEN))
            )
        return v

    @field_validator("quali_bestaetigt")
    @classmethod
    def _muss_bestaetigt_sein(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError(
                "Die Eignungs-/Qualifikationsprüfung muss bestätigt werden "
                "(quali_bestaetigt=true)"
            )
        return v


@router.get("/rollen", response_model=list[BestellungsRolleRead])
def list_rollen(
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
):
    """Kuratierte Allowlist der intern bestellbaren Rollen (Anzeige-Reihenfolge)."""
    return [
        BestellungsRolleRead(
            key=r.key,
            titel=r.titel,
            rechtsgrundlage=r.rechtsgrundlage,
            aufgaben=list(r.aufgaben),
            pflicht_id=r.pflicht_id,
            quali_hinweis=r.quali_hinweis,
        )
        for r in bestellung_cert_service.BESTELLUNGS_ROLLEN.values()
    ]


@router.post("", response_model=CertificateResponse, status_code=status.HTTP_201_CREATED)
def create_bestellung(
    payload: BestellungCreateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    from app.repositories.organization_repository import get_organization_by_id

    sm = (
        db.query(StaffMember)
        .filter(StaffMember.id == payload.staff_id, StaffMember.org_id == ctx.org_id)
        .one_or_none()
    )
    if sm is None:
        # Tenant-Isolation: fremde/unbekannte IDs sind ununterscheidbar (404).
        raise HTTPException(status_code=404, detail="Mitarbeiter:in nicht gefunden")

    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    return bestellung_cert_service.create_and_store_bestellung(
        db,
        org=org,
        staff=sm,
        rolle_key=payload.rolle,
        user_id=ctx.user.id,
    )
