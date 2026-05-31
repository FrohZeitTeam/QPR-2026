"""Cockpit-Branding — prefix /api/cockpit/branding (Issue #264).

Org-spezifische Branding-Konfiguration (Logo, Farben, Header-/Footer-Text)
für das QM-Cockpit. Pro Org/Standort frei wählbar.

Endpoints
---------
GET  /api/cockpit/branding         → aktuelle Konfig der eigenen Org.
PUT  /api/cockpit/branding         → Farben + Header/Footer setzen (Inhaber).
POST /api/cockpit/branding/logo    → Logo hochladen (Inhaber).
DEL  /api/cockpit/branding/logo    → Logo entfernen (Inhaber).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.repositories import branding_repository
from app.schemas.branding import BrandingResponse, BrandingUpdateRequest
from app.services import audit_service, branding_service

router = APIRouter(prefix="/api/cockpit/branding", tags=["branding"])


def _to_response(org) -> BrandingResponse:
    return BrandingResponse(
        logo_url=getattr(org, "logo_url", None),
        primary_color=getattr(org, "primary_color", None),
        secondary_color=getattr(org, "secondary_color", None),
        header_text=getattr(org, "header_text", None),
        footer_text=getattr(org, "footer_text", None),
    )


@router.get("", response_model=BrandingResponse)
def get_branding(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Aktuelle Branding-Konfig der Org (Tenant-Isolation via ctx.org_id)."""
    org = branding_repository.get_branding(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    return _to_response(org)


@router.put("", response_model=BrandingResponse)
def update_branding(
    payload: BrandingUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Aktualisiert Farben + Header/Footer. Logo: siehe /logo-Endpoint.

    Nur Inhaber:innen — Branding ist Außendarstellung, nicht jede:r QMB darf
    Farben & Headlines verschieben.
    """
    org = branding_repository.get_branding(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    updates = payload.model_dump(exclude_unset=True)
    org = branding_repository.update_branding(db, org, **updates)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="org.branding.update",
        entity_type="organization",
        entity_id=org.id,
        payload={"fields": sorted(updates.keys())},
    )
    return _to_response(org)


@router.post("/logo", response_model=BrandingResponse)
async def upload_branding_logo(
    file: UploadFile,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Multipart-Upload, max. 500 KB, MIME via Magic-Bytes geprüft.

    Akzeptiert PNG / JPG / SVG. Wir vertrauen NICHT auf das vom Client
    gemeldete content_type — der echte Typ wird aus den ersten Bytes ermittelt
    (Whitelist im branding_service).
    """
    raw = await file.read()
    if len(raw) == 0:
        raise HTTPException(status_code=400, detail="Leere Datei.")
    if len(raw) > branding_service.MAX_LOGO_BYTES:
        # 413 ist der semantisch richtige Status — der Client kann es nicht
        # einfach „noch einmal versuchen", er muss ein kleineres Bild liefern.
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Logo zu groß (max. {branding_service.MAX_LOGO_BYTES // 1024} KB)."
            ),
        )

    try:
        mime, public_url = branding_service.save_logo(raw, ctx.org_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    org = branding_repository.get_branding(db, ctx.org_id)
    if org is None:  # pragma: no cover — defensive
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    org = branding_repository.set_logo_url(db, org, public_url)

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="org.branding.logo.upload",
        entity_type="organization",
        entity_id=org.id,
        payload={"mime": mime, "bytes": len(raw)},
    )
    return _to_response(org)


@router.delete("/logo", response_model=BrandingResponse)
def delete_branding_logo(
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Entfernt Logo-Datei + leert logo_url."""
    org = branding_repository.get_branding(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    branding_service.delete_logo(ctx.org_id)
    org = branding_repository.set_logo_url(db, org, None)

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="org.branding.logo.delete",
        entity_type="organization",
        entity_id=org.id,
    )
    return _to_response(org)
