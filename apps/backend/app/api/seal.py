"""QM-Prüfsiegel — prefix /api/seal (#18, Verzeichnis #230).

GET  /api/seal                  → Siegel-Status der eigenen Org (authentifiziert).
GET  /api/seal/verify/{code}    → öffentliche Echtheitsprüfung (KEIN Login).
GET  /api/seal/directory        → öffentliches Verzeichnis (KEIN Login, #230).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.schemas.seal import (
    PublicSealResponse,
    SealDirectoryItem,
    SealDirectoryResponse,
    SealResponse,
    SealVerifyResponse,
)
from app.services import seal_service
from app.services.seal_service import SealError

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


@router.post("", response_model=SealResponse, status_code=201)
def create_seal(
    request: Request,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Stellt das Siegel für die EIGENE aktive Org aus (Issue #103).

    Hartes Gate: 422 wenn der Bearbeitungsstand unter dem Mindest-Schwellwert
    liegt — kein „1%-Siegel". Optional kann ``assessment_id`` (Query) ein
    bestimmtes Assessment der Org adressieren; ohne Angabe wird das neueste
    genutzt. Fremde Assessment-IDs → 404 (existenz-verbergend).
    """
    raw = request.query_params.get("assessment_id")
    try:
        assessment_id = int(raw) if raw is not None else None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Ungültige assessment_id") from exc

    try:
        data = seal_service.create_siegel(
            db, org_id=ctx.org_id, assessment_id=assessment_id
        )
    except SealError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e)) from e
    return SealResponse(**data)


def _optional_context(
    request: Request,
    db: Session = Depends(get_db),
) -> CurrentContext | None:
    """Versucht den CurrentContext aufzulösen, ohne 401 zu werfen.

    Wird vom öffentlichen Siegel-Endpoint genutzt — eingeloggte Nutzer sehen
    ihr eigenes Siegel mit voller View, anonyme Besucher bekommen die
    Public-View (sofern ``public_seal_optin``).
    """
    try:
        return get_current_context(request=request, bearer_token=None, db=db)
    except HTTPException:
        return None


@router.get("/public/{siegel_id}", response_model=PublicSealResponse)
def get_public_seal(
    siegel_id: int,
    ctx: CurrentContext | None = Depends(_optional_context),
    db: Session = Depends(get_db),
):
    """Öffentliche Siegel-Detail-View per ID — mit harter Org-Isolation (#103).

    - Eigene Org (authentifiziert): volle View (inkl. ``progress_pct``).
    - Fremde Org / Unauth: nur sichtbar wenn Org public_seal_optin=True UND
      Siegel ``eligible``. Sonst 404 (kein Existenz-Leak).
    """
    requesting_org_id = ctx.org_id if ctx is not None else None
    data = seal_service.get_public_siegel(
        db, siegel_id=siegel_id, requesting_org_id=requesting_org_id
    )
    if data is None:
        raise HTTPException(status_code=404, detail="Siegel nicht gefunden")

    # Für die eigene Org kommt der volle _payload zurück — auf das Public-Schema
    # mappen (zusätzliche Felder ignoriert Pydantic einfach).
    return PublicSealResponse(
        eligible=bool(data.get("eligible", False)),
        org_name=str(data.get("org_name", "")),
        pruefteil=data.get("pruefteil"),
        ampel=str(data.get("ampel", "n/a")),
        stand=data.get("stand"),
        code=str(data.get("code", "")),
    )


@router.delete("/{siegel_id}", status_code=204)
def delete_seal(
    siegel_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Löscht ein Siegel — NUR durch die Eigentümer-Org (Issue #103).

    Wir entfernen das Siegel hier durch Zurücksetzen des Assessments auf
    ``in_progress`` (rohes DELETE des Assessments würde Antworten + Evidenz
    mitreißen, was disproportional ist). Fremde Orgs → 404.
    """
    try:
        assessment = seal_service.assert_can_edit_siegel(
            db, siegel_id=siegel_id, ctx_org_id=ctx.org_id
        )
    except SealError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e)) from e

    if assessment.status == "completed":
        assessment.status = "in_progress"
        assessment.completed_at = None
        db.commit()
    return None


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
