"""QM-Prüfsiegel — prefix /api/seal (#18, Verzeichnis #230).

GET  /api/seal                  → Siegel-Status der eigenen Org (authentifiziert).
GET  /api/seal/verify/{code}    → öffentliche Echtheitsprüfung (KEIN Login).
GET  /api/seal/directory        → öffentliches Verzeichnis (KEIN Login, #230).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.schemas.seal import (
    SealDirectoryItem,
    SealDirectoryResponse,
    SealResponse,
    SealVerifyResponse,
)
from app.services import seal_service

router = APIRouter(prefix="/api/seal", tags=["seal"])


@router.get("", response_model=SealResponse)
def get_seal(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Siegel-Status der eigenen Org (Eignung + Verifikations-Code + Opt-In)."""
    data = seal_service.org_seal(db, ctx.org_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Noch keine Bestandsaufnahme vorhanden")
    return SealResponse(**data)


@router.get("/verify/{code}", response_model=SealVerifyResponse)
def verify_seal(code: str, db: Session = Depends(get_db)):
    """Öffentliche Verifikation per Code — ohne Login. Bestätigt nur die
    Selbst-Vorbereitung + Stand (keine amtliche Bewertung, keine Detaildaten)."""
    data = seal_service.verify(db, code)
    if data is None or not data.get("eligible"):
        # Unbekannter/abgelaufener/nicht-gültiger Code → kein gültiges Siegel.
        return SealVerifyResponse(valid=False, org_name="", pruefteil=None, stand=None)
    return SealVerifyResponse(
        valid=True,
        org_name=data["org_name"],
        pruefteil=data["pruefteil"],
        stand=data["stand"],
    )


# ─── Öffentliches Verzeichnis (Issue #230) ───────────────────────────────────


@router.get("/directory", response_model=SealDirectoryResponse)
def seal_directory(
    page: int = Query(1, ge=1, description="1-basiert"),
    page_size: int = Query(24, ge=1, le=100),
    bundesland: str | None = Query(None, description="Bundesland-Name aus PLZ-Heuristik"),
    pruefteil: str | None = Query(None, pattern="^(1a|1b)$"),
    ampel: str | None = Query(None, pattern="^(gruen|gelb)$"),
    db: Session = Depends(get_db),
):
    """Öffentliches /siegel-Verzeichnis — KEIN Auth.

    Liefert ausschließlich Orgs mit explizitem Opt-In
    (``organizations.public_seal_optin = TRUE``) UND aktuell gültigem Siegel
    (Ampel ∈ {gruen, gelb}). Backlink-Strategie statt Akquise-Kosten — siehe
    Issue #230. Filter sind kombinierbar.
    """
    data = seal_service.list_directory(
        db,
        page=page,
        page_size=page_size,
        bundesland=bundesland,
        pruefteil=pruefteil,
        ampel=ampel,
    )
    return SealDirectoryResponse(
        items=[SealDirectoryItem(**it) for it in data["items"]],
        total=data["total"],
        page=data["page"],
        page_size=data["page_size"],
    )
