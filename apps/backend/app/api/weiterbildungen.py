"""Weiterbildungs-Tracker-Endpunkte — prefix /api/weiterbildungen (Issue #275).

Verwaltet jährliche Pflicht-Weiterbildungen der Mitarbeiter:innen
(Erste-Hilfe, Hygiene, Brandschutz, Datenschutz, sonstige). Tenant-gebunden:
alle Reads + Writes laufen über ``ctx.org_id``. Mutierende Endpoints sind
Inhaber + QMB vorbehalten (``require_role``).

Endpunkte
---------
- ``GET    /api/weiterbildungen``         Liste, optional gefiltert
- ``POST   /api/weiterbildungen``         Neuanlage
- ``PUT    /api/weiterbildungen/{id}``    Vollständiges Update
- ``DELETE /api/weiterbildungen/{id}``    Hard-Delete
- ``GET    /api/weiterbildungen/alerts``  In 30 Tagen ablaufende Pflicht-Termine

Mitarbeiter:in-Zugehörigkeit wird strikt geprüft: gehört ein/e Mitarbeiter:in
zu einer fremden Org, gibt der Create/Update bewusst 404 zurück (keine
Org-ID-Probing-Lücke).
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.models.mitarbeiter_weiterbildung import (
    EXTERN_WEITERBILDUNGS_TYPEN,
    MitarbeiterWeiterbildung,
    WEITERBILDUNGS_TYPEN,
)
from app.models.staff_member import StaffMember
from app.schemas.mitarbeiter_weiterbildung import (
    WeiterbildungAlert,
    WeiterbildungCreateRequest,
    WeiterbildungResponse,
    WeiterbildungUpdateRequest,
)
from app.services import audit_service

router = APIRouter(prefix="/api/weiterbildungen", tags=["weiterbildungen"])


# Default-Vorlauf für Alerts. 30 Tage entspricht dem Fenster, das auch der
# Auto-Pilot-Mailtrigger nutzt — so sieht der Inhaber im Cockpit dieselben
# Einträge, die per Mail an die QMB rausgehen.
ALERT_WINDOW_DAYS = 30


def _ensure_staff_in_org(db: Session, org_id: int, mitarbeiter_id: int) -> StaffMember:
    """Holt eine MA-Zeile und stellt sicher, dass sie zur eigenen Org gehört.

    404 bei fremder Org — kein 403, damit man über die Status-Codes nicht
    erschließen kann, ob die ID überhaupt existiert.
    """
    sm = (
        db.query(StaffMember)
        .filter(
            StaffMember.id == mitarbeiter_id,
            StaffMember.org_id == org_id,
            StaffMember.deleted_at.is_(None),
        )
        .one_or_none()
    )
    if sm is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter:in nicht gefunden")
    return sm


def _get_or_404(db: Session, org_id: int, wb_id: int) -> MitarbeiterWeiterbildung:
    wb = (
        db.query(MitarbeiterWeiterbildung)
        .filter(
            MitarbeiterWeiterbildung.id == wb_id,
            MitarbeiterWeiterbildung.org_id == org_id,
        )
        .one_or_none()
    )
    if wb is None:
        raise HTTPException(status_code=404, detail="Weiterbildung nicht gefunden")
    return wb


@router.get("", response_model=list[WeiterbildungResponse])
def list_weiterbildungen(
    mitarbeiter_id: int | None = Query(default=None, gt=0),
    typ: str | None = Query(default=None, max_length=32),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Liste der Weiterbildungs-Einträge — optional gefiltert nach MA und Typ.

    Nur Einträge der eigenen Org. Sortierung: nach ``gueltig_bis`` aufsteigend,
    damit zuerst die bald ablaufenden Einträge oben stehen.
    """
    q = db.query(MitarbeiterWeiterbildung).filter(
        MitarbeiterWeiterbildung.org_id == ctx.org_id,
    )
    if mitarbeiter_id is not None:
        q = q.filter(MitarbeiterWeiterbildung.mitarbeiter_id == mitarbeiter_id)
    if typ is not None:
        if typ not in WEITERBILDUNGS_TYPEN:
            raise HTTPException(
                status_code=422,
                detail=f"typ muss einer von {WEITERBILDUNGS_TYPEN} sein",
            )
        q = q.filter(MitarbeiterWeiterbildung.weiterbildungs_typ == typ)
    rows = q.order_by(MitarbeiterWeiterbildung.gueltig_bis.asc()).all()
    return rows


@router.get("/alerts", response_model=list[WeiterbildungAlert])
def list_alerts(
    days: int = Query(default=ALERT_WINDOW_DAYS, ge=1, le=365),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Bald ablaufende Pflicht-Weiterbildungen der eigenen Org.

    Bereits abgelaufene Einträge (``gueltig_bis < heute``) sind ebenfalls mit
    drin — sie sind das dringendste Problem und sollen oben stehen. Cap auf
    ``days`` in die Zukunft, Default 30.
    """
    today = date.today()
    horizon = today + timedelta(days=days)

    rows = (
        db.query(MitarbeiterWeiterbildung, StaffMember)
        .join(StaffMember, StaffMember.id == MitarbeiterWeiterbildung.mitarbeiter_id)
        .filter(
            MitarbeiterWeiterbildung.org_id == ctx.org_id,
            MitarbeiterWeiterbildung.gueltig_bis <= horizon,
            # Soft-deleted MA filtern: sonst tauchen Geister-Alerts auf, deren
            # Person bereits aus dem Stamm entfernt wurde.
            StaffMember.deleted_at.is_(None),
        )
        .order_by(MitarbeiterWeiterbildung.gueltig_bis.asc())
        .all()
    )

    result: list[WeiterbildungAlert] = []
    for wb, sm in rows:
        result.append(
            WeiterbildungAlert(
                id=wb.id,
                mitarbeiter_id=wb.mitarbeiter_id,
                mitarbeiter_name=sm.full_name,
                weiterbildungs_typ=wb.weiterbildungs_typ,
                gueltig_bis=wb.gueltig_bis,
                tage_verbleibend=(wb.gueltig_bis - today).days,
            )
        )
    return result




_EXTERN_SPERRE_DETAIL = (
    "Für diesen Typ ist ein extern ausgestellter Nachweis erforderlich "
    "(z. B. Bescheinigung der ermächtigten Ausbildungsstelle, DGUV V1 § 26 / "
    "ASR A2.2). Bitte den Nachweis als Datei/Link in nachweis_datei_url "
    "hinterlegen — eine interne Selbstbescheinigung genügt nicht."
)


def _enforce_extern_nachweis(typ: str, nachweis_datei_url: str | None) -> None:
    """A6-Härtung: extern auszustellende Nachweise nicht ohne Beleg erfassen."""
    if typ in EXTERN_WEITERBILDUNGS_TYPEN and not (nachweis_datei_url or "").strip():
        raise HTTPException(status_code=422, detail=_EXTERN_SPERRE_DETAIL)


@router.post("", response_model=WeiterbildungResponse, status_code=status.HTTP_201_CREATED)
def create_weiterbildung(
    payload: WeiterbildungCreateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    # Tenant-Check: MA muss zur eigenen Org gehören (sonst 404).
    _ensure_staff_in_org(db, ctx.org_id, payload.mitarbeiter_id)

    if payload.gueltig_bis < payload.absolviert_am:
        raise HTTPException(
            status_code=422,
            detail="gueltig_bis darf nicht vor absolviert_am liegen",
        )

    _enforce_extern_nachweis(payload.weiterbildungs_typ, payload.nachweis_datei_url)

    wb = MitarbeiterWeiterbildung(
        org_id=ctx.org_id,
        mitarbeiter_id=payload.mitarbeiter_id,
        weiterbildungs_typ=payload.weiterbildungs_typ,
        absolviert_am=payload.absolviert_am,
        gueltig_bis=payload.gueltig_bis,
        nachweis_datei_url=payload.nachweis_datei_url,
        notiz=payload.notiz,
    )
    db.add(wb)
    db.commit()
    db.refresh(wb)
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action="weiterbildung.create",
        entity_type="mitarbeiter_weiterbildung", entity_id=wb.id,
        payload={"typ": wb.weiterbildungs_typ, "mitarbeiter_id": wb.mitarbeiter_id},
    )
    return wb


@router.put("/{wb_id}", response_model=WeiterbildungResponse)
def update_weiterbildung(
    wb_id: int,
    payload: WeiterbildungUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    wb = _get_or_404(db, ctx.org_id, wb_id)
    data = payload.model_dump(exclude_unset=True)

    # ``mitarbeiter_id`` ist bewusst NICHT änderbar — falls die Zuordnung
    # falsch war, neuen Eintrag anlegen + alten löschen. So bleibt die
    # Audit-Spur sauber.
    for k, v in data.items():
        setattr(wb, k, v)

    if wb.gueltig_bis < wb.absolviert_am:
        raise HTTPException(
            status_code=422,
            detail="gueltig_bis darf nicht vor absolviert_am liegen",
        )

    _enforce_extern_nachweis(wb.weiterbildungs_typ, wb.nachweis_datei_url)

    db.commit()
    db.refresh(wb)
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action="weiterbildung.update",
        entity_type="mitarbeiter_weiterbildung", entity_id=wb.id,
    )
    return wb


@router.delete("/{wb_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_weiterbildung(
    wb_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    wb = _get_or_404(db, ctx.org_id, wb_id)
    db.delete(wb)
    db.commit()
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action="weiterbildung.delete",
        entity_type="mitarbeiter_weiterbildung", entity_id=wb_id,
    )
    return None
