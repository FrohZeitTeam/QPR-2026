"""API: Protokoll-Generator — Teambesprechungen + interne Schulungen.

``POST /api/protokolle/team``      — Besprechungsprotokoll → qb5.audit_protokolle
``POST /api/protokolle/schulung``  — Schulungs-/Unterweisungsprotokoll →
qb5.fortbildungsnachweise, optional je Teilnehmer:in Teilnahmebescheinigung
(gehärteter A6-Pfad) und Weiterbildungs-Tracker-Eintrag.

A6-Härtungslinie: ``bestaetigung`` ist Pflicht (422), extern auszustellende
Qualifikationen (Ersthelfer/Brandschutzhelfer) sind als Thema und als
Tracker-Typ gesperrt — interne Schulungen ersetzen keine ermächtigte Stelle.
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.mitarbeiter_weiterbildung import (
    EXTERN_WEITERBILDUNGS_TYPEN,
    WEITERBILDUNGS_TYPEN,
)
from app.models.staff_member import StaffMember
from app.schemas.staff import CertificateResponse
from app.services import protokoll_service

router = APIRouter(prefix="/api/protokolle", tags=["protokolle"])

_EXTERN_THEMEN_KEYS = ("ersthelfer", "erste-hilfe", "erste hilfe", "brandschutzhelfer")


def _lade_teilnehmer(
    db: Session, org_id: int, teilnehmer_ids: list[int]
) -> list[StaffMember]:
    rows = (
        db.query(StaffMember)
        .filter(StaffMember.org_id == org_id, StaffMember.id.in_(teilnehmer_ids))
        .all()
    )
    by_id = {sm.id: sm for sm in rows}
    fehlend = [tid for tid in teilnehmer_ids if tid not in by_id]
    if fehlend:
        # Tenant-Isolation: fremde und unbekannte IDs sind ununterscheidbar.
        raise HTTPException(status_code=404, detail="Mitarbeiter:in nicht gefunden")
    # Reihenfolge der Anfrage beibehalten (Anzeige-Reihenfolge im PDF).
    return [by_id[tid] for tid in teilnehmer_ids]


class TeamProtokollRequest(BaseModel):
    titel: str = Field(min_length=3, max_length=200)
    datum: date
    leitung: str = Field(min_length=2, max_length=200)
    teilnehmer_ids: list[int] = Field(min_length=1, max_length=200)
    themen: str = Field(min_length=10, max_length=8000)
    beschluesse: str | None = Field(default=None, max_length=8000)

    @field_validator("titel", "leitung", "themen")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("darf nicht leer sein")
        return v.strip()


class SchulungRequest(BaseModel):
    """Interne Schulung dokumentieren — Protokoll + Zertifikate + Tracker.

    ``bestaetigung`` (A6): aktive Bestätigung, dass die Schulung wie angegeben
    durchgeführt wurde — wird im Audit-Log festgehalten.
    """

    thema: str = Field(min_length=3, max_length=300)
    datum: date
    referent: str = Field(min_length=2, max_length=200)
    inhalte: str = Field(min_length=10, max_length=4000)
    ue: float | None = Field(default=None, ge=0, le=1000)
    teilnehmer_ids: list[int] = Field(min_length=1, max_length=200)
    zertifikate_erstellen: bool = True
    tracker_typ: str | None = Field(default=None, max_length=32)
    gueltig_bis: date | None = None
    bestaetigung: bool

    @field_validator("thema", "referent", "inhalte")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("darf nicht leer sein")
        return v.strip()

    @field_validator("bestaetigung")
    @classmethod
    def _must_confirm(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError(
                "Die Durchführung muss aktiv bestätigt werden (bestaetigung=true)"
            )
        return v

    @field_validator("tracker_typ")
    @classmethod
    def _tracker_typ_intern(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v not in WEITERBILDUNGS_TYPEN:
            raise ValueError(
                f"tracker_typ muss einer von {WEITERBILDUNGS_TYPEN} sein"
            )
        if v in EXTERN_WEITERBILDUNGS_TYPEN:
            raise ValueError(
                "Für diesen Typ ist ein extern ausgestellter Nachweis "
                "erforderlich — eine interne Schulung genügt nicht "
                "(DGUV V1 § 26 / ASR A2.2)."
            )
        return v


class SchulungResponse(BaseModel):
    protokoll: CertificateResponse
    zertifikate: list[CertificateResponse]
    tracker_ids: list[int]


@router.post("/team", response_model=CertificateResponse, status_code=status.HTTP_201_CREATED)
def create_team_protokoll(
    payload: TeamProtokollRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    from app.repositories.organization_repository import get_organization_by_id

    teilnehmer = _lade_teilnehmer(db, ctx.org_id, payload.teilnehmer_ids)
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    return protokoll_service.create_and_store_team_protokoll(
        db,
        org=org,
        titel=payload.titel,
        datum=payload.datum,
        leitung=payload.leitung,
        teilnehmer=teilnehmer,
        themen=payload.themen,
        beschluesse=payload.beschluesse,
        user_id=ctx.user.id,
    )


@router.post("/schulung", response_model=SchulungResponse, status_code=status.HTTP_201_CREATED)
def create_schulung(
    payload: SchulungRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    from app.repositories.organization_repository import get_organization_by_id

    # A6-Sperre: extern auszustellende Qualifikationen nicht intern bescheinigen.
    thema_lc = payload.thema.lower()
    if any(k in thema_lc for k in _EXTERN_THEMEN_KEYS):
        raise HTTPException(
            status_code=422,
            detail=(
                "Dieses Thema erfordert einen extern ausgestellten Nachweis "
                "(ermächtigte Ausbildungsstelle, DGUV V1 § 26 / ASR A2.2) — "
                "bitte den Original-Nachweis hochladen statt intern zu schulen."
            ),
        )

    if payload.tracker_typ and payload.gueltig_bis is None:
        raise HTTPException(
            status_code=422,
            detail="gueltig_bis ist erforderlich, wenn ein Tracker-Eintrag angelegt wird",
        )
    if payload.gueltig_bis is not None and payload.gueltig_bis < payload.datum:
        raise HTTPException(
            status_code=422,
            detail="gueltig_bis darf nicht vor dem Schulungsdatum liegen",
        )

    teilnehmer = _lade_teilnehmer(db, ctx.org_id, payload.teilnehmer_ids)
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    result = protokoll_service.create_and_store_schulung(
        db,
        org=org,
        thema=payload.thema,
        datum=payload.datum,
        referent=payload.referent,
        inhalte=payload.inhalte,
        ue=payload.ue,
        teilnehmer=teilnehmer,
        zertifikate_erstellen=payload.zertifikate_erstellen,
        tracker_typ=payload.tracker_typ,
        gueltig_bis=payload.gueltig_bis,
        user_id=ctx.user.id,
    )
    return SchulungResponse(
        protokoll=result["protokoll"],
        zertifikate=result["zertifikate"],
        tracker_ids=result["tracker_ids"],
    )
