"""Repository fuer MappeItem (Issue #269).

Alle Queries strikt ``org_id``-scoped — die org_id stammt im API-Layer
ausschliesslich aus ``ctx.org_id``. Der ``reorder()``-Aufruf validiert
zusaetzlich, dass JEDE uebergebene ID zur eigenen Org gehoert und KEIN
fremder/unbekannter Eintrag dabei ist; andernfalls ``ValueError`` (das
API-Layer mappt auf HTTP 422).
"""
from __future__ import annotations

from datetime import datetime
from collections.abc import Sequence

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.mappe_item import MappeItem


def list_for_org(db: Session, *, org_id: int) -> Sequence[MappeItem]:
    """Liefert alle Items einer Org sortiert nach order_index, dann id."""
    return db.execute(
        select(MappeItem)
        .where(MappeItem.org_id == org_id)
        .order_by(MappeItem.order_index.asc(), MappeItem.id.asc())
    ).scalars().all()


def get(db: Session, *, org_id: int, item_id: int) -> MappeItem | None:
    """Org-gescopte Einzelabfrage."""
    return db.execute(
        select(MappeItem).where(
            MappeItem.id == item_id,
            MappeItem.org_id == org_id,
        )
    ).scalar_one_or_none()


def _next_order_index(db: Session, *, org_id: int) -> int:
    """Naechster freier order_index fuer die Org (max + 1, sonst 0)."""
    current_max = db.execute(
        select(MappeItem.order_index)
        .where(MappeItem.org_id == org_id)
        .order_by(MappeItem.order_index.desc())
        .limit(1)
    ).scalar_one_or_none()
    if current_max is None:
        return 0
    return int(current_max) + 1


def create(
    db: Session,
    *,
    org_id: int,
    title: str,
    content_html: str,
) -> MappeItem:
    """Legt ein neues Item ans Ende der Liste."""
    row = MappeItem(
        org_id=org_id,
        title=title,
        content_html=content_html,
        order_index=_next_order_index(db, org_id=org_id),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_content(
    db: Session,
    *,
    org_id: int,
    item_id: int,
    title: str,
    content_html: str,
) -> MappeItem | None:
    """Updated Titel + HTML eines Items (org-gescopt)."""
    row = get(db, org_id=org_id, item_id=item_id)
    if row is None:
        return None
    row.title = title
    row.content_html = content_html
    row.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, *, org_id: int, item_id: int) -> bool:
    """Loescht ein Item (org-gescopt). True bei Erfolg, False wenn nicht gefunden."""
    row = get(db, org_id=org_id, item_id=item_id)
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def reorder(
    db: Session,
    *,
    org_id: int,
    item_ids_in_order: list[int],
) -> Sequence[MappeItem]:
    """Setzt order_index fuer eine geordnete Liste von Item-IDs.

    Validierung (strict):
      * Jede ID muss zur Org gehoeren (sonst ``ValueError``).
      * Die uebergebene Liste muss EXAKT die ID-Menge der Org abdecken — kein
        Drop, kein zusaetzlicher Eintrag, keine Duplikate. So koennen wir die
        Reorder-Operation als idempotenten "set-all" interpretieren und
        muessen uns nicht um stale views des Frontends sorgen.

    Implementierung: ein einziges transaktionales Update pro ID via
    ``Session.execute(update(...).where(...))`` — alle Aenderungen werden
    in einem Commit gemeinsam persistiert oder gar nicht.
    """
    # Duplikate sofort ablehnen (sonst wuerde set() den Eingangs-Konflikt
    # verbergen und der Folge-Check waere irreführend).
    if len(set(item_ids_in_order)) != len(item_ids_in_order):
        raise ValueError("Doppelte item_ids im Reorder-Payload.")

    existing = list_for_org(db, org_id=org_id)
    existing_ids = {row.id for row in existing}
    incoming_ids = set(item_ids_in_order)

    if incoming_ids != existing_ids:
        # Detail-Mismatch fuer Debug-Logs, aber NICHT an den Client leaken —
        # das API-Layer setzt eine generische Fehlermeldung.
        raise ValueError(
            "item_ids decken nicht exakt die Org-Items ab "
            f"(missing={existing_ids - incoming_ids}, "
            f"unknown={incoming_ids - existing_ids})."
        )

    now = datetime.utcnow()
    for new_index, item_id in enumerate(item_ids_in_order):
        db.execute(
            update(MappeItem)
            .where(
                MappeItem.id == item_id,
                # org_id-Filter doppelt absichern — Defense in depth: selbst
                # wenn die obere Validierung umgangen werden sollte, kann
                # ueber diesen WHERE keine fremde Zeile geschrieben werden.
                MappeItem.org_id == org_id,
            )
            .values(order_index=new_index, updated_at=now)
        )
    db.commit()

    return list_for_org(db, org_id=org_id)
