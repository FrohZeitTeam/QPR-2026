"""Push-Update-API — neue Atlas-Pflichten als Org-Notification (Issue #276).

Endpoints
---------
GET  /api/updates             — ungelesene Updates der aktiven Org
PUT  /api/updates/{id}/gelesen — markiert eine Notification als gelesen

Tenant-Isolation strict via ``ctx.org_id`` (Cookie-Session) — niemals aus
Body/Path. ``notification_id`` aus dem Pfad wird IMMER zusaetzlich gegen
``ctx.org_id`` gefiltert (siehe ``atlas_update_repository.get_for_org``).

Rollen-Gate: ``PUT`` (mutierend) darf nur ``inhaber`` oder ``qmb`` — damit
fremde MA-Rollen den ``gelesen``-Flag nicht versehentlich verschieben.
GET ist fuer alle Org-Rollen offen — die Glocke gehoert ins Top-Header
fuer jeden Eingeloggten.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.repositories import atlas_update_repository

router = APIRouter(prefix="/api/updates", tags=["updates"])


# ── Schemas ─────────────────────────────────────────────────────────────────


class UpdateNotificationOut(BaseModel):
    """UI-Repraesentation einer Notification."""

    id: int
    atlas_update_id: int
    atlas_version: str
    neu_hinzugefuegt: list[str]
    gelesen: bool
    gelesen_am: str | None
    created_at: str


class UpdatesResponse(BaseModel):
    """Liste plus Gesamt-Zaehler fuer das Badge."""

    items: list[UpdateNotificationOut]
    ungelesen_count: int


# ── Endpoints ───────────────────────────────────────────────────────────────


@router.get("", response_model=UpdatesResponse)
def list_updates(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> UpdatesResponse:
    """Liefert ungelesene Updates der Org + Counter fuer die Glocke."""
    rows = atlas_update_repository.list_for_org(
        db, org_id=ctx.org_id, nur_ungelesen=True,
    )
    items = [
        UpdateNotificationOut(
            id=note.id,
            atlas_update_id=upd.id,
            atlas_version=upd.atlas_version,
            neu_hinzugefuegt=list(upd.neu_hinzugefuegt or []),
            gelesen=note.gelesen,
            gelesen_am=note.gelesen_am.isoformat() if note.gelesen_am else None,
            created_at=note.created_at.isoformat(),
        )
        for note, upd in rows
    ]
    return UpdatesResponse(
        items=items,
        ungelesen_count=atlas_update_repository.count_ungelesen(
            db, org_id=ctx.org_id,
        ),
    )


@router.put("/{notification_id}/gelesen", response_model=UpdateNotificationOut)
def mark_update_gelesen(
    notification_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
) -> UpdateNotificationOut:
    """Markiert die Notification als gelesen. Fremde Org → 404."""
    note = atlas_update_repository.get_for_org(
        db, notification_id=notification_id, org_id=ctx.org_id,
    )
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Update nicht gefunden",
        )

    atlas_update_repository.mark_gelesen(db, notification=note)
    db.commit()
    db.refresh(note)

    # AtlasUpdate fuer Response-Payload nachladen.
    from app.models.atlas_update import AtlasUpdate
    upd = db.get(AtlasUpdate, note.atlas_update_id)
    assert upd is not None  # FK-Constraint garantiert Existenz
    return UpdateNotificationOut(
        id=note.id,
        atlas_update_id=upd.id,
        atlas_version=upd.atlas_version,
        neu_hinzugefuegt=list(upd.neu_hinzugefuegt or []),
        gelesen=note.gelesen,
        gelesen_am=note.gelesen_am.isoformat() if note.gelesen_am else None,
        created_at=note.created_at.isoformat(),
    )
