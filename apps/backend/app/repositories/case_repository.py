"""Case-Repository — alle Queries hart org-scoped (Cross-Tenant-404-Garantie)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.case_plausibility import CareCase, CaseChainLink, CasePlausibilityFinding

_UNSET = object()


# ─── CareCase ──────────────────────────────────────────────────────────────────


def create_case(
    db: Session,
    *,
    org_id: int,
    person_ref: str,
    pruefteil: str,
    mobilitaet: str | None = None,
    kognition: str | None = None,
    hkp_aufwand: str | None = None,
    in_musterstichprobe: bool = False,
    created_by_user_id: int | None = None,
) -> CareCase:
    case = CareCase(
        org_id=org_id,
        person_ref=person_ref,
        pruefteil=pruefteil,
        mobilitaet=mobilitaet,
        kognition=kognition,
        hkp_aufwand=hkp_aufwand,
        in_musterstichprobe=in_musterstichprobe,
        status="aktiv",
        created_by_user_id=created_by_user_id,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return case


def get_case(db: Session, org_id: int, token: str) -> CareCase | None:
    return (
        db.query(CareCase)
        .filter(CareCase.public_token == token, CareCase.org_id == org_id)
        .one_or_none()
    )


def list_cases(
    db: Session,
    org_id: int,
    *,
    status: str | None = None,
    in_musterstichprobe: bool | None = None,
    mobilitaet: str | None = None,
    kognition: str | None = None,
    hkp_aufwand: str | None = None,
) -> list[CareCase]:
    q = db.query(CareCase).filter(CareCase.org_id == org_id)
    if status is not None:
        q = q.filter(CareCase.status == status)
    if in_musterstichprobe is not None:
        q = q.filter(CareCase.in_musterstichprobe == in_musterstichprobe)
    if mobilitaet is not None:
        q = q.filter(CareCase.mobilitaet == mobilitaet)
    if kognition is not None:
        q = q.filter(CareCase.kognition == kognition)
    if hkp_aufwand is not None:
        q = q.filter(CareCase.hkp_aufwand == hkp_aufwand)
    return q.order_by(CareCase.id.desc()).all()


def update_case(
    db: Session,
    org_id: int,
    token: str,
    *,
    person_ref: object = _UNSET,
    pruefteil: object = _UNSET,
    mobilitaet: object = _UNSET,
    kognition: object = _UNSET,
    hkp_aufwand: object = _UNSET,
    in_musterstichprobe: object = _UNSET,
    status: object = _UNSET,
) -> CareCase | None:
    case = get_case(db, org_id, token)
    if case is None:
        return None
    if person_ref is not _UNSET:
        case.person_ref = person_ref  # type: ignore[assignment]
    if pruefteil is not _UNSET:
        case.pruefteil = pruefteil  # type: ignore[assignment]
    if mobilitaet is not _UNSET:
        case.mobilitaet = mobilitaet  # type: ignore[assignment]
    if kognition is not _UNSET:
        case.kognition = kognition  # type: ignore[assignment]
    if hkp_aufwand is not _UNSET:
        case.hkp_aufwand = hkp_aufwand  # type: ignore[assignment]
    if in_musterstichprobe is not _UNSET:
        case.in_musterstichprobe = in_musterstichprobe  # type: ignore[assignment]
    if status is not _UNSET:
        case.status = status  # type: ignore[assignment]
    case.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(case)
    return case


# ─── ChainLink ─────────────────────────────────────────────────────────────────


def upsert_chain_link(
    db: Session,
    *,
    org_id: int,
    case_id: int,
    qb_key: str,
    aspect_code: str,
    glied: str,
    signal: str,
    signal_strang: str,
    item_code: str | None = None,
    belegt_durch_event_id: int | None = None,
    note: str | None = None,
) -> CaseChainLink:
    """Setzt ein Kettenglied (UNIQUE case_id+aspect_code+glied → Upsert)."""
    existing = (
        db.query(CaseChainLink)
        .filter(
            CaseChainLink.org_id == org_id,
            CaseChainLink.case_id == case_id,
            CaseChainLink.aspect_code == aspect_code,
            CaseChainLink.glied == glied,
        )
        .one_or_none()
    )
    if existing is not None:
        existing.qb_key = qb_key
        existing.signal = signal
        existing.signal_strang = signal_strang
        existing.item_code = item_code
        existing.belegt_durch_event_id = belegt_durch_event_id
        existing.note = note
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing

    link = CaseChainLink(
        org_id=org_id,
        case_id=case_id,
        qb_key=qb_key,
        aspect_code=aspect_code,
        glied=glied,
        signal=signal,
        signal_strang=signal_strang,
        item_code=item_code,
        belegt_durch_event_id=belegt_durch_event_id,
        note=note,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


# ─── Finding ───────────────────────────────────────────────────────────────────


def get_finding(
    db: Session, org_id: int, case_id: int, finding_id: int
) -> CasePlausibilityFinding | None:
    return (
        db.query(CasePlausibilityFinding)
        .filter(
            CasePlausibilityFinding.id == finding_id,
            CasePlausibilityFinding.case_id == case_id,
            CasePlausibilityFinding.org_id == org_id,
        )
        .one_or_none()
    )


def set_vertretbar(
    db: Session, finding: CasePlausibilityFinding, vertretbar: bool
) -> CasePlausibilityFinding:
    finding.vertretbar = vertretbar
    db.commit()
    db.refresh(finding)
    return finding
