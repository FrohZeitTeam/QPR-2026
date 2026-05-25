"""Fall-/Plausibilitäts-Endpunkte (Projekt P3, R2) — prefix /api/cases.

Alle tenant-scoped, Cross-Tenant → 404 (existenz-verbergend, wie der übrige
Tenant-Schutz). Pseudonym-Validierung server-seitig in den Schemas; ein Treffer
auf das Klardaten-Muster führt zu 422.

⚠️ HAFTUNGSNAHES MODUL — gibt KEINE „grünen" Ergebnis-Signale vor dokumentierter
Fachabnahme aus (case_plausibility_service.FACHABNAHME_AKTIV).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.db.session import get_db
from app.repositories import case_repository
from app.schemas.case import (
    CaseCreateRequest,
    CaseResponse,
    CaseUpdateRequest,
    ChainLinkUpdateRequest,
    VertretbarRequest,
)
from app.services import audit_service, case_plausibility_service

router = APIRouter(prefix="/api/cases", tags=["cases"])


def _req_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


def _get_case_or_404(db: Session, org_id: int, token: str):
    case = case_repository.get_case(db, org_id, token)
    if case is None:
        # Cross-Tenant + nicht existent → identisch 404 (Existenz verbergen).
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fall nicht gefunden"
        )
    return case


# ─── P8-Schnittstelle (vor /{token}, damit der Pfad nicht als Token greift) ─────


@router.get("/plausibilitaet")
def fall_plausibilitaet(
    qb_key: str | None = Query(default=None),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """(§6.4b) Flache FallBefund-Liste über alle Fälle der Org (für P8)."""
    befunde = case_plausibility_service.get_fall_plausibilitaet(
        db, ctx.org_id, qb_key=qb_key
    )
    return [
        {
            "fall_id": b.fall_id,
            "qb_key": b.qb_key,
            "aspekt_code": b.aspekt_code,
            "item_code": b.item_code,
            "kettenglied": b.kettenglied,
            "glied_intern": b.glied_intern,
            "signal": b.signal,
            "plausibilitaets_befund": b.plausibilitaets_befund,
            "begruendung": b.begruendung,
            "bewertungstyp": b.bewertungstyp,
        }
        for b in befunde
    ]


# ─── Stichproben-Vorschlag (vor /{token}) ───────────────────────────────────────


@router.get("/stichprobe/vorschlag")
def stichprobe_vorschlag(
    ziel: int = Query(default=9, ge=1, le=50),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """(§7) Schlägt einen ~9er-Mix nach Differenzierungsmerkmalen vor + Sammelsicht.

    Liefert die schwächsten Glieder über die vorgeschlagene Auswahl (= die
    wahrscheinlichsten Prüferfragen am Prüftag). KEINE Gesamtnote.
    """
    cases = case_repository.list_cases(db, ctx.org_id, status="aktiv")
    case_dicts = [
        {
            "token": c.public_token,
            "mobilitaet": c.mobilitaet,
            "kognition": c.kognition,
            "hkp_aufwand": c.hkp_aufwand,
        }
        for c in cases
    ]
    chosen_tokens = case_plausibility_service.suggest_stichprobe(case_dicts, ziel=ziel)

    vorschlag = []
    schwaechste: list[dict] = []
    for c in cases:
        if c.public_token not in chosen_tokens:
            continue
        detail = case_plausibility_service.build_case_plausibility(
            db, ctx.org_id, c.public_token
        )
        erg = (detail or {}).get("straenge", {}).get("ergebnisqualitaet", {})
        vorschlag.append(
            {
                "public_token": c.public_token,
                "person_ref": c.person_ref,
                "mobilitaet": c.mobilitaet,
                "kognition": c.kognition,
                "hkp_aufwand": c.hkp_aufwand,
                "ergebnis_ampel": erg.get("ampel"),
            }
        )
        for g in erg.get("schwaechste_glieder", []):
            schwaechste.append({"person_ref": c.person_ref, **g})

    return {
        "vorschlag": vorschlag,
        "schwaechste_glieder": schwaechste,
        "ziel": ziel,
        "disclaimer": "Selbsteinschätzung, keine MD-Bewertung und keine Qualitätsnote.",
    }


# ─── LIST ────────────────────────────────────────────────────────────────────


@router.get("", response_model=list[CaseResponse])
def list_cases(
    status_filter: str | None = Query(default=None, alias="status"),
    in_musterstichprobe: bool | None = Query(default=None),
    mobilitaet: str | None = Query(default=None),
    kognition: str | None = Query(default=None),
    hkp_aufwand: str | None = Query(default=None),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    cases = case_repository.list_cases(
        db,
        ctx.org_id,
        status=status_filter,
        in_musterstichprobe=in_musterstichprobe,
        mobilitaet=mobilitaet,
        kognition=kognition,
        hkp_aufwand=hkp_aufwand,
    )
    return [CaseResponse.model_validate(c) for c in cases]


# ─── CREATE ──────────────────────────────────────────────────────────────────


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CaseCreateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    from app.repositories.organization_repository import get_organization_by_id

    pruefteil = payload.pruefteil
    if pruefteil is None:
        org = get_organization_by_id(db, ctx.org_id)
        pruefteil = org.pruefteil if org is not None else "1a"

    case = case_repository.create_case(
        db,
        org_id=ctx.org_id,
        person_ref=payload.person_ref,
        pruefteil=pruefteil,
        mobilitaet=payload.mobilitaet,
        kognition=payload.kognition,
        hkp_aufwand=payload.hkp_aufwand,
        in_musterstichprobe=payload.in_musterstichprobe,
        created_by_user_id=ctx.user.id,
    )
    ip, ua = _req_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="case.create",
        entity_type="care_case",
        entity_id=case.id,
        ip_address=ip,
        user_agent=ua,
    )
    return CaseResponse.model_validate(case)


# ─── GET (Detail inkl. Kette + Befunde) ─────────────────────────────────────────


@router.get("/{token}")
def get_case_detail(
    token: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    detail = case_plausibility_service.build_case_plausibility(db, ctx.org_id, token)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fall nicht gefunden"
        )
    return detail


# ─── UPDATE Stammdaten ───────────────────────────────────────────────────────


@router.put("/{token}", response_model=CaseResponse)
def update_case(
    token: str,
    payload: CaseUpdateRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    _get_case_or_404(db, ctx.org_id, token)
    fields = {
        k: v
        for k, v in payload.model_dump().items()
        if k in payload.model_fields_set
    }
    case = case_repository.update_case(db, ctx.org_id, token, **fields)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fall nicht gefunden"
        )
    return CaseResponse.model_validate(case)


# ─── Kettenglied setzen (triggert Befund-Neuberechnung) ─────────────────────────


@router.put("/{token}/chain/{aspect_code}/{glied}")
def set_chain_link(
    token: str,
    aspect_code: str,
    glied: str,
    payload: ChainLinkUpdateRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    if glied not in case_plausibility_service.GLIED_INTERN:
        raise HTTPException(status_code=422, detail="Unbekanntes Kettenglied")

    case = _get_case_or_404(db, ctx.org_id, token)

    # Optionalen Event-Beleg gegen die Org prüfen (Cross-Tenant-Schutz).
    if payload.belegt_durch_event_id is not None:
        from app.repositories import event_repository

        ev = event_repository.get_event(db, ctx.org_id, payload.belegt_durch_event_id)
        if ev is None:
            raise HTTPException(status_code=404, detail="Ereignis nicht gefunden")

    case_repository.upsert_chain_link(
        db,
        org_id=ctx.org_id,
        case_id=case.id,
        qb_key=payload.qb_key,
        aspect_code=aspect_code,
        glied=glied,
        signal=payload.signal,
        signal_strang=payload.signal_strang,
        item_code=payload.item_code,
        belegt_durch_event_id=payload.belegt_durch_event_id,
        note=payload.note,
    )
    # Befunde neu materialisieren (§4.3).
    case_plausibility_service.recompute_findings(db, ctx.org_id, case.id)

    detail = case_plausibility_service.build_case_plausibility(db, ctx.org_id, token)
    return detail


# ─── Plausibilität (volles Detail, Alias für Mappe/UI) ──────────────────────────


@router.get("/{token}/plausibility")
def case_plausibility(
    token: str,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    detail = case_plausibility_service.build_case_plausibility(db, ctx.org_id, token)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Fall nicht gefunden"
        )
    return detail


# ─── Befund als „vertretbar" quitten (deckt nie zu) ─────────────────────────────


@router.post("/{token}/findings/{finding_id}/vertretbar")
def set_finding_vertretbar(
    token: str,
    finding_id: int,
    payload: VertretbarRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    case = _get_case_or_404(db, ctx.org_id, token)
    finding = case_repository.get_finding(db, ctx.org_id, case.id, finding_id)
    if finding is None:
        raise HTTPException(status_code=404, detail="Befund nicht gefunden")
    # [FACHABNAHME] Die Quittung vermerkt nur „im Gespräch erklärbar" — sie ändert
    # WEDER Schwere NOCH Ampel (§6.3 Pkt 5: deckt fachliche Nicht-Plausibilität nicht zu).
    case_repository.set_vertretbar(db, finding, payload.vertretbar)
    return {
        "id": finding.id,
        "vertretbar": finding.vertretbar,
        "hinweis": (
            "Die Vertretbarkeits-Quittung ändert weder die Schwere noch die "
            "Ergebnis-Ampel — sie vermerkt nur, dass der Punkt im Gespräch erklärbar ist."
        ),
    }
