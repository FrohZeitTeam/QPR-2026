"""QM-Prüfsiegel — prefix /api/seal (#18).

GET /api/seal           → Siegel-Status der eigenen Org (authentifiziert).
GET /api/seal/verify/{code} → öffentliche Echtheitsprüfung (KEIN Login).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.schemas.seal import SealResponse, SealVerifyResponse
from app.services import seal_service

router = APIRouter(prefix="/api/seal", tags=["seal"])


@router.get("", response_model=SealResponse)
def get_seal(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Siegel-Status der eigenen Org (Eignung + Verifikations-Code)."""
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
