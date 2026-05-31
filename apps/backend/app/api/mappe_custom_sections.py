"""Mappe Custom-Sections — eigene Trennblaetter ohne Pflicht-Bindung (Issue #270).

Endpoints
---------
POST   /api/mappe/custom-section              — neuen Custom-Abschnitt anlegen
PUT    /api/mappe/custom-section/{item_id}    — Custom-Abschnitt editieren (nur custom-section!)
DELETE /api/mappe/custom-section/{item_id}    — Custom-Abschnitt loeschen (nur custom-section!)

Hinweis zur Pfadwahl
--------------------
Die URL ``/api/mappe/items/{id}`` wird parallel von Issue #269 (generische
Items + Reorder) belegt. Damit es keinen Router-Konflikt gibt, sind die
Custom-Section-Operationen hier explizit unter ``/api/mappe/custom-section``
einsortiert. Der Diskriminator ``section_typ`` ist ohnehin der einzige
verlaessliche Filter — das URL-Prefix macht die Absicht im Frontend klar.

Designentscheidungen
--------------------
* Atlas-gebundene Items (``section_typ='standard'``) sind unantastbar — PUT/DELETE
  werfen 409 Conflict. Atlas-Items entstehen aus der Pflichten-Sammlung; sie zu
  bearbeiten waere semantisch falsch (der Editor-Knopf gehoert in den Atlas).
* Tenant-Isolation strict via ``ctx.org_id`` — niemals aus Body/Path/Query.
* Role-Gate ``require_role('inhaber', 'qmb')`` fuer alle schreibenden Endpoints.
* HTML-Sanitization via ``sanitize_template_html`` (Welle 2, nh3-Allowlist) auf
  ``beschreibung``/``custom_beschreibung``, bevor in die DB geschrieben wird.
* Existenz-Verberger: fremde/unbekannte ID -> 404, kein 401/403-Leak. Der
  Repository-Layer scoped sowieso auf ``org_id``, doppelter Schutz.
"""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.mappe_item import MappeItem
from app.repositories import mappe_item_repository
from app.schemas.mappe_custom_section import (
    MappeCustomSectionCreate,
    MappeCustomSectionUpdate,
    MappeItemRead,
)
from app.services.html_sanitizer import sanitize_template_html


router = APIRouter(prefix="/api/mappe", tags=["mappe-custom-sections"])


SECTION_TYP_STANDARD = "standard"
SECTION_TYP_CUSTOM = "custom-section"


def _to_read(row) -> MappeItemRead:
    return MappeItemRead(
        id=row.id,
        section_typ=row.section_typ,
        title=row.title,
        content_html=row.content_html,
        order_index=row.order_index,
        custom_titel=row.custom_titel,
        custom_beschreibung=row.custom_beschreibung,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.post(
    "/custom-section",
    response_model=MappeItemRead,
    status_code=status.HTTP_201_CREATED,
)
def create_custom_section(
    payload: MappeCustomSectionCreate = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
) -> MappeItemRead:
    """Legt einen neuen Custom-Abschnitt am Ende der Mappen-Item-Liste an.

    ``title``/``content_html`` werden mit den Custom-Daten gespiegelt, damit
    die bestehende Reorder-/Listing-Pipeline (atlas-gebundene Items teilen sich
    die gleiche Tabelle) ohne Sonderfall funktioniert. Der Diskriminator
    ``section_typ='custom-section'`` markiert die Zeile fuer PUT/DELETE-Gates.
    """
    safe_beschreibung = sanitize_template_html(payload.beschreibung)

    # Atomar in einem einzigen INSERT erzeugen — sonst existiert die Zeile
    # zwischenzeitlich als 'standard' (server_default) und ist bei
    # 2nd-commit-failure als 'Phantom-standard' nicht mehr ueber den
    # Custom-Section-Endpoint loeschbar (409 Conflict).
    row = MappeItem(
        org_id=ctx.org_id,
        title=payload.titel,
        content_html=safe_beschreibung,
        order_index=mappe_item_repository._next_order_index(db, org_id=ctx.org_id),
        section_typ=SECTION_TYP_CUSTOM,
        custom_titel=payload.titel,
        custom_beschreibung=safe_beschreibung,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_read(row)


@router.put(
    "/custom-section/{item_id}",
    response_model=MappeItemRead,
)
def update_custom_section(
    item_id: int,
    payload: MappeCustomSectionUpdate = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
) -> MappeItemRead:
    """Aktualisiert Titel + Beschreibung eines Custom-Abschnitts.

    Verweigert mit 409, wenn das Item ein atlas-gebundenes ``standard``-Item
    ist — Atlas-Items werden nur ueber die Pflichten-Pipeline geaendert.
    """
    row = mappe_item_repository.get(db, org_id=ctx.org_id, item_id=item_id)
    if row is None:
        # Existenz-Verberger: nicht zwischen "gibt's nicht" und "fremde Org"
        # unterscheiden — das Repository scoped bereits auf ctx.org_id.
        raise HTTPException(status_code=404, detail="Mappen-Item nicht gefunden")

    if row.section_typ != SECTION_TYP_CUSTOM:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Atlas-gebundene Items koennen nicht hier bearbeitet werden — "
                "bitte im Atlas anpassen."
            ),
        )

    safe_beschreibung = sanitize_template_html(payload.custom_beschreibung)
    row.custom_titel = payload.custom_titel
    row.custom_beschreibung = safe_beschreibung
    # title/content_html spiegeln, damit die Listing/Reorder-Pipeline konsistent
    # bleibt (atlas + custom teilen sich dieselbe Tabelle).
    row.title = payload.custom_titel
    row.content_html = safe_beschreibung
    db.commit()
    db.refresh(row)
    return _to_read(row)


@router.delete(
    "/custom-section/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_custom_section(
    item_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
) -> None:
    """Loescht einen Custom-Abschnitt. Atlas-gebundene Items werden mit 409
    abgelehnt — die haben Pflicht-Bindung und sind nicht frei loeschbar.
    """
    row = mappe_item_repository.get(db, org_id=ctx.org_id, item_id=item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Mappen-Item nicht gefunden")

    if row.section_typ != SECTION_TYP_CUSTOM:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Atlas-gebundene Items koennen nicht geloescht werden — "
                "sie haengen an einer Pflicht."
            ),
        )

    db.delete(row)
    db.commit()
    return None
