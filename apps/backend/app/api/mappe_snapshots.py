"""Mappen-Snapshot-API — Erstellen/Listen/Download/Loeschen (Issue #272).

Tenant-Isolation strict via ``ctx.org_id`` (Cookie-Session) — niemals aus
Body/Path/Query. ``snapshot_id`` aus dem Pfad wird IMMER zusaetzlich gegen
die eigene Org gefiltert (siehe ``mappe_snapshot_service.get_snapshot``).

Rollen-Gate: nur ``inhaber`` und ``qmb`` duerfen Snapshots erstellen oder
loeschen. GET (Liste/Download) ist fuer jeden Eingeloggten der Org offen —
ein Snapshot ist nichts anderes als ein Abzug der eigenen Mappe.
"""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.services import audit_service, mappe_snapshot_service

router = APIRouter(prefix="/api/mappe", tags=["mappe"])


# ── Request/Response-Schemas ────────────────────────────────────────────────


class SnapshotCreateRequest(BaseModel):
    """Optionales Label zum Snapshot (Plain Text, max. 120 Zeichen).

    Bewusst KEIN HTML — Label wird nur fuer die UI-Liste angezeigt und
    landet im ``manifest.json``. Falls in Zukunft HTML noetig wuerde, ist
    ``app.services.html_sanitizer.sanitize_template_html`` zu nutzen.
    """
    label: str | None = Field(default=None, max_length=120)


class SnapshotResponse(BaseModel):
    """UI-Repraesentation eines Snapshots."""
    id: int
    created_at: str
    created_by: int | None
    label: str | None
    size_bytes: int
    item_count: int


def _to_response(snap) -> SnapshotResponse:
    return SnapshotResponse(
        id=snap.id,
        created_at=snap.created_at.isoformat(),
        created_by=snap.created_by,
        label=snap.label,
        size_bytes=snap.size_bytes,
        item_count=snap.item_count,
    )


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


# ── Endpoints ───────────────────────────────────────────────────────────────


@router.post(
    "/snapshot",
    response_model=SnapshotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_snapshot(
    request: Request,
    payload: SnapshotCreateRequest = Body(default_factory=SnapshotCreateRequest),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Erzeugt einen neuen Mappen-Snapshot (ZIP + manifest.json).

    Auto-Rotation: aelteste Snapshots ueber das Limit (10/Org) werden im
    Service-Layer geloescht — der Inhaber muss nichts aufraeumen.
    """
    # Label normalisieren — Whitespace strippen, leere Strings → None.
    label = (payload.label or "").strip() or None
    if label and len(label) > 120:
        # Pydantic max_length greift schon, doppelt sicher:
        label = label[:120]

    snap = mappe_snapshot_service.build_snapshot(
        db,
        org_id=ctx.org_id,
        user_id=ctx.user.id,
        label=label,
    )

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="mappe.snapshot_created",
        entity_type="mappe_snapshot",
        entity_id=snap.id,
        ip_address=ip,
        user_agent=ua,
        payload={
            "label": label,
            "size_bytes": snap.size_bytes,
            "item_count": snap.item_count,
        },
    )
    return _to_response(snap)


@router.get("/snapshots", response_model=list[SnapshotResponse])
def list_snapshots(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Snapshots der aktiven Org — neueste zuerst."""
    snaps = mappe_snapshot_service.list_snapshots(db, ctx.org_id)
    return [_to_response(s) for s in snaps]


@router.get("/snapshots/{snapshot_id}/download")
def download_snapshot(
    snapshot_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Streamt den ZIP-Snapshot. Fremde Org → 404."""
    snap = mappe_snapshot_service.get_snapshot(
        db, snapshot_id=snapshot_id, org_id=ctx.org_id,
    )
    if snap is None:
        raise HTTPException(status_code=404, detail="Snapshot nicht gefunden")

    path = mappe_snapshot_service.resolve_zip_path(snap)
    if path is None:
        # Datei fehlt physisch — DB-Eintrag verwaist.
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Snapshot-Datei ist nicht mehr verfuegbar",
        )

    label_part = ""
    if snap.label:
        # Sehr defensive Dateiname-Saeuberung — der Browser zeigt den Namen.
        safe_label = "".join(
            ch for ch in snap.label if ch.isalnum() or ch in (" ", "-", "_")
        ).strip().replace(" ", "_")[:40]
        if safe_label:
            label_part = f"_{safe_label}"
    download_name = f"mappe_snapshot_{snap.id}{label_part}.zip"

    return FileResponse(
        str(path),
        media_type="application/zip",
        filename=download_name,
    )


@router.delete("/snapshots/{snapshot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_snapshot(
    snapshot_id: int,
    request: Request,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Loescht Snapshot inkl. ZIP-Datei. Fremde Org → 404."""
    snap = mappe_snapshot_service.get_snapshot(
        db, snapshot_id=snapshot_id, org_id=ctx.org_id,
    )
    if snap is None:
        raise HTTPException(status_code=404, detail="Snapshot nicht gefunden")

    snap_id = snap.id
    mappe_snapshot_service.delete_snapshot(db, snap)

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="mappe.snapshot_deleted",
        entity_type="mappe_snapshot",
        entity_id=snap_id,
        ip_address=ip,
        user_agent=ua,
        payload={},
    )
    return None
