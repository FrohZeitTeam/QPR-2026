"""Personalstamm-Endpunkte — prefix /api/staff.

Mitarbeitende des Dienstes (Rollen/Qualifikationen) für Dokumentengenerierung
und QPR-Personalnachweise. Tenant-gebunden; Schreibzugriff Inhaber/QMB.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.models.staff_member import STAFF_FUNCTIONS, StaffMember
from app.schemas.staff import (
    CertificateCreateRequest,
    CertificateResponse,
    StaffMemberCreateRequest,
    StaffMemberResponse,
    StaffMemberUpdateRequest,
)
from app.services import audit_service

router = APIRouter(prefix="/api/staff", tags=["staff"])


def _clean_functions(fns: list[str] | None) -> list[str]:
    if not fns:
        return []
    # Reihenfolge erhalten, Duplikate raus, nur erlaubte Werte
    seen: list[str] = []
    for f in fns:
        if f in STAFF_FUNCTIONS and f not in seen:
            seen.append(f)
    return seen


def _get_or_404(db: Session, org_id: int, staff_id: int) -> StaffMember:
    sm = (
        db.query(StaffMember)
        .filter(
            StaffMember.id == staff_id,
            StaffMember.org_id == org_id,
            StaffMember.deleted_at.is_(None),
        )
        .one_or_none()
    )
    if sm is None:
        raise HTTPException(status_code=404, detail="Mitarbeiter:in nicht gefunden")
    return sm


@router.get("/qualification-check")
def qualification_check(
    item_code: str = Query(...),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Automatischer Qualifikations-Check einer Readiness-Frage gegen den
    Mitarbeiterstamm. Liefert {status, message, members} oder null, wenn für die
    Frage kein Check existiert."""
    from app.services.staff_qualification_check import check_for_item

    return check_for_item(item_code, ctx.org_id, db)


@router.get("", response_model=list[StaffMemberResponse])
def list_staff(
    active_only: bool = Query(default=False),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    q = db.query(StaffMember).filter(
        StaffMember.org_id == ctx.org_id, StaffMember.deleted_at.is_(None)
    )
    if active_only:
        q = q.filter(StaffMember.is_active.is_(True))
    rows = q.order_by(StaffMember.last_name, StaffMember.first_name).all()
    return rows


@router.post("", response_model=StaffMemberResponse, status_code=status.HTTP_201_CREATED)
def create_staff(
    payload: StaffMemberCreateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    sm = StaffMember(
        org_id=ctx.org_id,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        phone=payload.phone,
        functions=_clean_functions(payload.functions),
        primary_qualification=payload.primary_qualification,
        qualification_date=payload.qualification_date,
        weiterbildung_ue=payload.weiterbildung_ue,
        additional_qualifications=payload.additional_qualifications or [],
        training_history=payload.training_history or [],
        employment_date=payload.employment_date,
        is_active=payload.is_active,
    )
    db.add(sm)
    db.commit()
    db.refresh(sm)
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id, action="staff.create",
        entity_type="staff_member", entity_id=sm.id,
    )
    return sm


@router.patch("/{staff_id}", response_model=StaffMemberResponse)
def update_staff(
    staff_id: int,
    payload: StaffMemberUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    sm = _get_or_404(db, ctx.org_id, staff_id)
    data = payload.model_dump(exclude_unset=True)
    if "functions" in data and data["functions"] is not None:
        data["functions"] = _clean_functions(data["functions"])
    for k, v in data.items():
        setattr(sm, k, v)
    db.commit()
    db.refresh(sm)
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id, action="staff.update",
        entity_type="staff_member", entity_id=sm.id,
    )
    return sm


@router.post(
    "/{staff_id}/certificate",
    response_model=CertificateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_certificate(
    staff_id: int,
    payload: CertificateCreateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Erzeugt aus einer Fortbildung ein Teilnahmebescheinigungs-PDF und legt es
    als Dokument im Fortbildungsnachweis-Slot der Prüfungsmappe ab.

    Body: entweder {training_index} (Verweis auf training_history-Eintrag) ODER
    {theme, date?, hours?}. Fremde Org → 404 (Tenant-Isolation via _get_or_404).
    """
    from app.repositories.organization_repository import get_organization_by_id
    from app.services import fortbildung_cert_service

    sm = _get_or_404(db, ctx.org_id, staff_id)

    theme = payload.theme
    training_date = payload.training_date
    hours = payload.hours

    if payload.training_index is not None:
        history = sm.training_history or []
        if payload.training_index >= len(history):
            raise HTTPException(
                status_code=404, detail="Fortbildungseintrag nicht gefunden"
            )
        entry = history[payload.training_index] or {}
        theme = theme or entry.get("theme")
        if training_date is None:
            training_date = fortbildung_cert_service._parse_date(entry.get("date"))
        if hours is None and entry.get("hours") is not None:
            try:
                hours = float(entry.get("hours"))
            except (TypeError, ValueError):
                hours = None

    if not (theme and theme.strip()):
        raise HTTPException(
            status_code=422, detail="Thema der Fortbildung ist erforderlich"
        )

    # A6-Härtung: extern auszustellende Qualifikationen (Ersthelfer- /
    # Brandschutzhelfer-Ausbildung) dürfen nicht als interne
    # Teilnahmebescheinigung erzeugt werden — der MD erwartet den Nachweis
    # der ermächtigten Stelle. Stattdessen: Original-Nachweis hochladen
    # bzw. im Weiterbildungs-Tracker verlinken.
    _extern_theme = theme.lower()
    if any(k in _extern_theme for k in ("ersthelfer", "erste-hilfe", "erste hilfe", "brandschutzhelfer")):
        raise HTTPException(
            status_code=422,
            detail=(
                "Dieses Thema erfordert einen extern ausgestellten Nachweis "
                "(ermächtigte Ausbildungsstelle, DGUV V1 § 26 / ASR A2.2). "
                "Bitte den Original-Nachweis hochladen statt eine interne "
                "Teilnahmebescheinigung zu erzeugen."
            ),
        )

    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    doc = fortbildung_cert_service.create_and_store_certificate(
        db,
        org=org,
        staff=sm,
        theme=theme,
        training_date=training_date,
        hours=hours,
        user_id=ctx.user.id,
        referent=payload.referent,
        inhalte=payload.inhalte,
    )
    return doc


@router.delete("/{staff_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_staff(
    staff_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    from datetime import datetime

    sm = _get_or_404(db, ctx.org_id, staff_id)
    sm.deleted_at = datetime.utcnow()
    db.commit()
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id, action="staff.delete",
        entity_type="staff_member", entity_id=staff_id,
    )
    return None
