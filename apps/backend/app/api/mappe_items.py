"""Mappen-Editor — Items + Drag-and-Drop-Reorder (Issue #269).

Endpoints
---------
* ``GET    /api/mappe/items``           — Liste sortiert nach order_index
* ``POST   /api/mappe/items``           — neues Item (Inhaber/Q&MB)
* ``PUT    /api/mappe/items/{id}``      — Titel + HTML aktualisieren
* ``DELETE /api/mappe/items/{id}``      — Eintrag loeschen
* ``POST   /api/mappe/items/reorder``   — Reihenfolge per ID-Liste setzen

Tenant-Isolation
----------------
``ctx.org_id`` ist die EINZIGE Quelle der org_id — niemals aus Body, Path
oder Query. Das Repository validiert in ``reorder()`` zusaetzlich, dass die
uebergebenen Item-IDs ausnahmslos zur eigenen Org gehoeren; sonst 422.

Rollen
------
Schreibende Operationen erfordern Rolle ``inhaber`` oder ``qmb``; Lesen ist
fuer alle eingeloggten Org-Mitglieder erlaubt.

HTML-Hygiene
------------
``content_html`` durchlaeuft vor INSERT/UPDATE den ``sanitize_template_html``
aus Welle 2 — kein XSS-Vektor aus dem Tiptap-Editor.
"""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.models.mappe_item import MappeItem
from app.repositories import mappe_item_repository as repo
from app.services.html_sanitizer import sanitize_template_html


router = APIRouter(prefix="/api/mappe/items", tags=["mappe-items"])


# ── Schemas ──────────────────────────────────────────────────────────────────


class MappeItemRead(BaseModel):
    id: int
    title: str
    content_html: str
    order_index: int


class MappeItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content_html: str = Field(default="", max_length=200_000)


class MappeItemUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content_html: str = Field(default="", max_length=200_000)


class MappeItemsReorderRequest(BaseModel):
    """Geordnete Liste der Item-IDs in gewuenschter Reihenfolge.

    Muss EXAKT die ID-Menge der eigenen Org enthalten — keine Drops, keine
    Unbekannten, keine Duplikate.
    """

    item_ids: list[int] = Field(..., min_length=0)


def _to_read(row: MappeItem) -> MappeItemRead:
    return MappeItemRead(
        id=row.id,
        title=row.title,
        content_html=row.content_html or "",
        order_index=row.order_index,
    )


# ── Endpoints ────────────────────────────────────────────────────────────────


@router.get("", response_model=list[MappeItemRead])
def list_items(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Alle Items der aktiven Org, sortiert nach order_index."""
    rows = repo.list_for_org(db, org_id=ctx.org_id)
    return [_to_read(r) for r in rows]


@router.post(
    "",
    response_model=MappeItemRead,
    status_code=status.HTTP_201_CREATED,
)
def create_item(
    payload: MappeItemCreate = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Legt ein neues Item ans Ende der Liste an."""
    row = repo.create(
        db,
        org_id=ctx.org_id,
        title=payload.title.strip(),
        content_html=sanitize_template_html(payload.content_html or ""),
    )
    return _to_read(row)


@router.put("/{item_id}", response_model=MappeItemRead)
def update_item(
    item_id: int,
    payload: MappeItemUpdate = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Aktualisiert Titel + HTML eines Items (org-gescopt)."""
    row = repo.update_content(
        db,
        org_id=ctx.org_id,
        item_id=item_id,
        title=payload.title.strip(),
        content_html=sanitize_template_html(payload.content_html or ""),
    )
    if row is None:
        # Existenz-Verberger fuer fremde IDs.
        raise HTTPException(status_code=404, detail="Item nicht gefunden")
    return _to_read(row)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Loescht ein Item (org-gescopt)."""
    if not repo.delete(db, org_id=ctx.org_id, item_id=item_id):
        raise HTTPException(status_code=404, detail="Item nicht gefunden")
    return None


@router.post("/reorder", response_model=list[MappeItemRead])
def reorder_items(
    payload: MappeItemsReorderRequest = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Setzt die Reihenfolge aller Mappen-Items der eigenen Org.

    422 bei:
      * Duplikaten im Payload
      * fremder/unbekannter ID
      * fehlender ID (Liste nicht deckungsgleich mit der Org-Menge)

    Antwort: vollstaendige, jetzt sortierte Liste — der Client kann sie
    direkt fuer das endgueltige Reconcile-Update benutzen.
    """
    try:
        rows = repo.reorder(
            db,
            org_id=ctx.org_id,
            item_ids_in_order=list(payload.item_ids),
        )
    except ValueError as exc:
        # Generische Fehlermeldung — der Detail-Mismatch (welche IDs fehlen
        # bzw. fremd sind) bleibt im Server-Log, damit kein Tenant-Side-
        # Channel ueber die Fehlermeldung gebaut wird.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Reorder ungueltig — item_ids muss exakt der eigenen "
                "Org-Item-Liste entsprechen (keine Duplikate, keine Fremden)."
            ),
        ) from exc
    return [_to_read(r) for r in rows]
