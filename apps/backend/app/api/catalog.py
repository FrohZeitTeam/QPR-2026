"""Katalog-Endpunkte — prefix /api/catalog.

Globaler Checklisten-Katalog (nicht org-mutierend).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.repositories import checklist_repository
from app.repositories.organization_repository import get_organization_by_id
from app.schemas.catalog import CatalogAspectResponse, CatalogItemResponse, CatalogTreeResponse, CatalogVersionMeta

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


def _build_tree_response(
    db: Session, version_id: int, org=None
) -> tuple[CatalogTreeResponse, object]:
    """Hilfsfunktion: Baut CatalogTreeResponse aus version_id.

    Mit `org` werden nicht angebotene Spezial-Aspekte (AKI/pHKP) ausgeblendet.
    """
    from app.repositories.checklist_repository import get_tree, filter_tree_for_org
    from app.models.checklist import ChecklistVersion

    cv = db.get(ChecklistVersion, version_id)
    if cv is None:
        raise HTTPException(status_code=404, detail="Katalogversion nicht gefunden")

    aspects_raw = get_tree(db, version_id)
    if org is not None:
        aspects_raw = filter_tree_for_org(aspects_raw, org)
    total = sum(len(a._items) for a in aspects_raw)

    aspects_resp = []
    for aspect in aspects_raw:
        items_resp = [
            CatalogItemResponse(
                id=item.id,
                item_code=item.item_code,
                text=item.text,
                help_text=item.help_text,
                evidence_hint=item.evidence_hint,
                sort_order=item.sort_order,
            )
            for item in aspect._items
        ]
        aspects_resp.append(
            CatalogAspectResponse(
                id=aspect.id,
                qb_key=aspect.qb_key,
                qb_title=aspect.qb_title,
                aspect_code=aspect.aspect_code,
                aspect_title=aspect.aspect_title,
                sort_order=aspect.sort_order,
                bewertungstyp=getattr(aspect, "bewertungstyp", "ABCD"),
                auftragsabhaengig=getattr(aspect, "auftragsabhaengig", False),
                filter_hinweis=getattr(aspect, "filter_hinweis", None),
                items=items_resp,
            )
        )

    return CatalogTreeResponse(
        version=CatalogVersionMeta(
            id=cv.id,
            pruefteil=cv.pruefteil,
            version=cv.version,
            valid_from=cv.valid_from,
            is_active=cv.is_active,
            created_at=cv.created_at,
        ),
        aspects=aspects_resp,
        total_items=total,
    )


@router.get("/active", response_model=CatalogTreeResponse)
def get_active_catalog(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Aktive Katalogversion für den Prüfteil der aktuellen Org (als Baum)."""
    org = get_organization_by_id(db, ctx.org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")

    cv = checklist_repository.get_active_version(db, org.pruefteil)
    if cv is None:
        raise HTTPException(
            status_code=404,
            detail=f"Keine aktive Katalogversion für Prüfteil {org.pruefteil}",
        )

    return _build_tree_response(db, cv.id, org=org)


@router.get("/versions", response_model=list[CatalogVersionMeta])
def list_catalog_versions(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Alle verfügbaren Katalogversionen."""
    versions = checklist_repository.list_versions(db)
    return [
        CatalogVersionMeta(
            id=v.id,
            pruefteil=v.pruefteil,
            version=v.version,
            valid_from=v.valid_from,
            is_active=v.is_active,
            created_at=v.created_at,
        )
        for v in versions
    ]
