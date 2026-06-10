"""API: Prüfmodus v0 — Termin + Lage-Aggregat (Produktplan §3.4, A8-light).

``GET  /api/pruefung/lage``    — Countdown + Live-Aggregat: Fälligkeiten bis
zum Termin (Pflicht-Kalender), ablaufende Weiterbildungs-Nachweise und der
Mappen-Stand. Reine Lese-Aggregation über bestehende Services — keine
Materialisierung, keine zweite Wahrheit (Kritik-Konsequenz: kein
org_pflicht_lage-Cache vor belegtem Bedarf).
``PUT  /api/pruefung/termin``  — Termin setzen/ändern (Upsert, eine Zeile/Org).
``DELETE /api/pruefung/termin`` — Termin entfernen.

Haftungslinie (P8-Disclaimer-Regime): das Aggregat beschreibt Bearbeitungs-
und Belegstand — niemals eine Bestehens-Prognose.
"""
from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.pruefung_termin import PruefungTermin
from app.models.staff_member import StaffMember
from app.repositories import document_repository
from app.services import audit_service, mappe_slots

router = APIRouter(prefix="/api/pruefung", tags=["pruefung"])

_RW = require_role("inhaber", "qmb")


class TerminUpsertRequest(BaseModel):
    termin: date
    notiz: str | None = Field(default=None, max_length=500)


class FaelligkeitRead(BaseModel):
    pflicht_id: str
    titel: str
    faellig_am: date
    mahn_typ: str


class WeiterbildungsAblaufRead(BaseModel):
    mitarbeiter_name: str
    weiterbildungs_typ: str
    gueltig_bis: date
    tage_verbleibend: int


class MappeStandRead(BaseModel):
    slots_required: int
    slots_fulfilled: int
    coverage_percent: float


class PruefungLageRead(BaseModel):
    termin: date | None
    notiz: str | None
    tage_bis: int | None
    faelligkeiten: list[FaelligkeitRead]
    weiterbildungs_ablaeufe: list[WeiterbildungsAblaufRead]
    mappe: MappeStandRead | None


def _get_termin(db: Session, org_id: int) -> PruefungTermin | None:
    return (
        db.query(PruefungTermin)
        .filter(PruefungTermin.org_id == org_id)
        .one_or_none()
    )


@router.get("/lage", response_model=PruefungLageRead)
def get_lage(
    request: Request,
    ctx: CurrentContext = Depends(_RW),
    db: Session = Depends(get_db),
):
    from app.api.cockpit_atlas import _get_atlas_repo
    from app.services.calendar_generator import generate_calendar_for_org

    heute = date.today()
    row = _get_termin(db, ctx.org_id)
    termin = row.termin if row else None
    tage_bis = (termin - heute).days if termin else None

    # Horizont: bis zum Termin (mind. 30, max. 180 Tage) — ohne Termin 60 Tage.
    if tage_bis is not None and tage_bis >= 0:
        horizon = min(max(tage_bis, 30), 180)
    else:
        horizon = 60

    # Pflicht-Fälligkeiten aus dem bestehenden Kalender-Generator (K2-Quelle).
    faelligkeiten: list[FaelligkeitRead] = []
    try:
        atlas_repo = _get_atlas_repo(request)
        eintraege = generate_calendar_for_org(
            atlas_repo, db, ctx.org_id, horizon_days=horizon
        )
        faelligkeiten = [
            FaelligkeitRead(
                pflicht_id=e.pflicht_id,
                titel=e.titel,
                faellig_am=e.faellig_am,
                mahn_typ=e.mahn_typ,
            )
            for e in eintraege[:20]
        ]
    except HTTPException:
        # Atlas nicht geladen (503-Pfad) → Lage ohne Kalender-Block liefern,
        # statt die ganze Seite zu blockieren.
        faelligkeiten = []

    # Ablaufende Weiterbildungs-Nachweise im selben Horizont.
    grenze = heute.toordinal() + horizon
    wb_rows = (
        db.query(MitarbeiterWeiterbildung, StaffMember)
        .join(StaffMember, StaffMember.id == MitarbeiterWeiterbildung.mitarbeiter_id)
        .filter(
            MitarbeiterWeiterbildung.org_id == ctx.org_id,
            StaffMember.deleted_at.is_(None),
        )
        .all()
    )
    ablaeufe = [
        WeiterbildungsAblaufRead(
            mitarbeiter_name=f"{sm.first_name} {sm.last_name}",
            weiterbildungs_typ=wb.weiterbildungs_typ,
            gueltig_bis=wb.gueltig_bis,
            tage_verbleibend=(wb.gueltig_bis - heute).days,
        )
        for wb, sm in wb_rows
        if wb.gueltig_bis.toordinal() <= grenze
    ]
    ablaeufe.sort(key=lambda a: a.tage_verbleibend)

    # Mappen-Stand (Beleg-Seite der Lage).
    try:
        from app.services import org_service

        org = org_service.get_org(db, ctx.org_id)
        docs = document_repository.list_docs(db, ctx.org_id)
        cov = mappe_slots.compute_coverage(org.pruefteil, docs, heute)
        mappe = MappeStandRead(
            slots_required=cov["overall"]["slots_required"],
            slots_fulfilled=cov["overall"]["slots_fulfilled"],
            coverage_percent=cov["overall"]["coverage_percent"],
        )
    except Exception:
        mappe = None

    return PruefungLageRead(
        termin=termin,
        notiz=row.notiz if row else None,
        tage_bis=tage_bis,
        faelligkeiten=faelligkeiten,
        weiterbildungs_ablaeufe=ablaeufe[:20],
        mappe=mappe,
    )


@router.put("/termin", response_model=PruefungLageRead)
def upsert_termin(
    payload: TerminUpsertRequest,
    request: Request,
    ctx: CurrentContext = Depends(_RW),
    db: Session = Depends(get_db),
):
    if payload.termin < date.today():
        raise HTTPException(
            status_code=422,
            detail="Der Prüfungstermin darf nicht in der Vergangenheit liegen.",
        )
    row = _get_termin(db, ctx.org_id)
    if row is None:
        row = PruefungTermin(org_id=ctx.org_id, termin=payload.termin, notiz=payload.notiz)
        db.add(row)
        action = "pruefung.termin.create"
    else:
        row.termin = payload.termin
        row.notiz = payload.notiz
        row.updated_at = datetime.utcnow()
        action = "pruefung.termin.update"
    db.commit()
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action=action, entity_type="pruefung_termin", entity_id=row.id,
        payload={"termin": payload.termin.isoformat()},
    )
    return get_lage(request, ctx, db)


@router.delete("/termin", status_code=status.HTTP_204_NO_CONTENT)
def delete_termin(
    ctx: CurrentContext = Depends(_RW),
    db: Session = Depends(get_db),
):
    row = _get_termin(db, ctx.org_id)
    if row is None:
        return
    db.delete(row)
    db.commit()
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action="pruefung.termin.delete", entity_type="pruefung_termin", entity_id=row.id,
        payload={},
    )
