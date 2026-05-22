"""Mappen-Soll-Coverage-API (Phase 1).

Liefert die Soll-Ist-Abdeckung der Prüfungsmappe auf Basis des Slot-Katalogs.
Rein lesend, additiv — verändert keine bestehende Route.
"""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.repositories import document_repository
from app.services import mappe_slots, org_service

router = APIRouter(prefix="/api/mappe", tags=["mappe"])


@router.get("/coverage")
def get_coverage(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Soll-Ist-Abdeckung der Mappe (Prozent je QB + gesamt, Warnungen)."""
    org = org_service.get_org(db, ctx.org_id)
    docs = document_repository.list_docs(db, ctx.org_id)
    return mappe_slots.compute_coverage(org.pruefteil, docs, date.today())


@router.get("/slots")
def get_slots(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Soll-Slots des Prüfteils mit aktuellem Status + zugeordneten Dokumenten."""
    org = org_service.get_org(db, ctx.org_id)
    docs = document_repository.list_docs(db, ctx.org_id)
    return {
        "pruefteil": org.pruefteil,
        "slots": mappe_slots.compute_slots(org.pruefteil, docs, date.today()),
    }
