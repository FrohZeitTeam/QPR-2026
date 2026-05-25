"""Fristen-Wächter / „Heute"-Überblick — prefix /api/cockpit (#14).

Liefert den ruhigen Tages-Blick: ablaufende Dokumente + fällige/überfällige
Maßnahmen, oder „heute ist alles grün". Rein lesend, org-scoped.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.schemas.cockpit import CockpitTodayResponse
from app.services import cockpit_service

router = APIRouter(prefix="/api/cockpit", tags=["cockpit"])


@router.get("/today", response_model=CockpitTodayResponse)
def get_today_overview(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Tages-Überblick: Fristen (Dokumente) + offene/überfällige Maßnahmen."""
    return cockpit_service.today_overview(db, ctx.org_id)
