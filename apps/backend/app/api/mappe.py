"""Mappen-Soll-Coverage-API (Phase 1) + 1-Klick-MD-Versand (Issue #231).

Liefert die Soll-Ist-Abdeckung der Prüfungsmappe und stellt den signierten
7-Tage-Download-Link bereit, mit dem Inhaber die Mappe direkt an den
Medizinischen Dienst verschicken können (statt sie selbst per Mail
weiterzuleiten).
"""

from __future__ import annotations

import os
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.core.settings import settings
from app.db.session import get_db
from app.repositories import document_repository
from app.repositories.organization_repository import (
    get_organization_by_id,
    get_organization_with_staff,
)
from app.models.mappe_share import MappeShare
from app.services import (
    audit_service,
    email_service,
    mappe_share_service,
    mappe_slots,
    org_service,
    pruefungsmappe_service,
)
from app.services.mappe_share_service import ShareExpiredError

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


# ─── Share-Endpoints (Issue #231) ────────────────────────────────────────────


class MappeShareCreateRequest(BaseModel):
    """E-Mail-Adresse des MD-Empfängers."""

    recipient_email: EmailStr = Field(..., description="E-Mail-Adresse des MD-Prüfers")


class MappeShareResponse(BaseModel):
    """UI-Repräsentation eines Shares — inkl. Status für Listenansicht."""

    id: int
    recipient_email: str
    expires_at: str
    created_at: str
    download_count: int
    downloaded_at_first: str | None
    downloaded_at_last: str | None
    revoked_at: str | None
    status: str
    share_url: str


def _build_share_url(token: str) -> str:
    """Konstruiert die Public-URL zum Mappe-Share.

    Vorrang hat ``settings.frontend_base_url`` (Prod = qpr.froehlichdienste.de);
    Fallback ist der Backend-API-Pfad selbst, falls keine Frontend-URL konfiguriert
    ist — dann erhält der MD direkt den Download.
    """
    base = (settings.frontend_base_url or "").rstrip("/")
    if base:
        return f"{base}/mappe-share/{token}"
    return f"/api/mappe/share/{token}/download"


def _to_response(share, share_url: str | None = None) -> MappeShareResponse:
    return MappeShareResponse(
        id=share.id,
        recipient_email=share.recipient_email,
        expires_at=share.expires_at.isoformat(),
        created_at=share.created_at.isoformat(),
        download_count=share.download_count or 0,
        downloaded_at_first=share.downloaded_at_first.isoformat() if share.downloaded_at_first else None,
        downloaded_at_last=share.downloaded_at_last.isoformat() if share.downloaded_at_last else None,
        revoked_at=share.revoked_at.isoformat() if share.revoked_at else None,
        status=mappe_share_service.derive_status(share),
        share_url=share_url or _build_share_url(share.signed_token),
    )


def _send_share_email_bg(
    *,
    to: str,
    org_name: str,
    download_url: str,
    expires_at,
    sender_name: str | None,
) -> None:
    """Hintergrund-Task: Mail-Versand schluckt jegliche Exceptions — der Versand
    darf den Request-Flow niemals abbrechen (siehe email_service.send_email)."""
    try:
        email_service.send_mappe_share(
            to=to,
            org_name=org_name,
            download_url=download_url,
            expires_at=expires_at,
            sender_name=sender_name,
        )
    except Exception:
        # Schluck-Logging übernimmt send_email selbst; defensiv noch ein Catch-All,
        # damit ein BG-Task niemals den Worker zerlegt.
        pass


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


@router.post(
    "/share",
    response_model=MappeShareResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_mappe_share(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: MappeShareCreateRequest = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Erzeugt einen signierten 7-Tage-Mappen-Link und verschickt ihn per E-Mail.

    Auth: nur Inhaber dürfen die Mappe an externe Stellen freigeben — Q&MB
    sollen das nicht ohne Inhaber-Freigabe können (Sozialdatenschutz).
    Versand erfolgt asynchron via BackgroundTasks, damit der UI-Klick auch bei
    langsamer SMTP-Antwort schnell zurückkommt.
    """
    share = mappe_share_service.create_share(
        db,
        org_id=ctx.org_id,
        recipient_email=str(payload.recipient_email),
        created_by_user_id=ctx.user.id,
    )
    download_url = _build_share_url(share.signed_token)

    sender_name = " ".join(
        part for part in (ctx.user.first_name, ctx.user.last_name) if part
    ).strip() or None
    org = get_organization_by_id(db, ctx.org_id)
    org_name = org.name if org else ""

    background_tasks.add_task(
        _send_share_email_bg,
        to=share.recipient_email,
        org_name=org_name,
        download_url=download_url,
        expires_at=share.expires_at,
        sender_name=sender_name,
    )

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="mappe.share_created",
        entity_type="mappe_share",
        entity_id=share.id,
        ip_address=ip,
        user_agent=ua,
        payload={
            "recipient_email": share.recipient_email,
            "expires_at": share.expires_at.isoformat(),
        },
    )

    return _to_response(share, download_url)


@router.get("/share", response_model=list[MappeShareResponse])
def list_mappe_shares(
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Alle Shares der aktiven Org — neueste zuerst (UI-Liste)."""
    shares = mappe_share_service.list_shares_for_org(db, ctx.org_id)
    return [_to_response(s) for s in shares]


@router.post(
    "/share/{share_id}/revoke",
    response_model=MappeShareResponse,
)
def revoke_mappe_share(
    share_id: int,
    request: Request,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Widerruft einen Share vor Ablauf. Public-Endpoint liefert ab sofort 410."""
    share = db.get(MappeShare, share_id)
    if share is None or share.org_id != ctx.org_id:
        # Existenz-Verberger: fremde/unbekannte ID → 404
        raise HTTPException(status_code=404, detail="Share nicht gefunden")
    mappe_share_service.revoke(db, share)

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="mappe.share_revoked",
        entity_type="mappe_share",
        entity_id=share.id,
        ip_address=ip,
        user_agent=ua,
        payload={"recipient_email": share.recipient_email},
    )
    return _to_response(share)


@router.get("/share/{token}/download")
def download_mappe_share(
    token: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """PUBLIC Endpoint — kein Auth, nur Token. Liefert das aktuelle Mappen-ZIP.

    Validierung:
      - Unbekanntes Token   → 404 (existenz-verbergend)
      - Abgelaufen/widerrufen → 410 Gone (RFC: Ressource war existent, ist
        aber dauerhaft entfernt — semantisch korrekter als 403 oder 404)

    Audit (mit IP/UA): ``mappe.share_downloaded`` — wichtiger Trust-Signal für
    den Inhaber („Der MD hat um 14:32 Uhr geöffnet").
    """
    try:
        share = mappe_share_service.validate_token(db, token)
    except ShareExpiredError as exc:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail=str(exc))
    except ValueError:
        # Existenz-Verberger: kein 401 → 404
        raise HTTPException(status_code=404, detail="Share nicht gefunden")

    # Zähler/Zeitstempel sofort hochziehen — auch wenn ZIP-Build später scheitert,
    # ist der Zugriff dokumentiert (Audit-Wahrheit > Statistik-Genauigkeit).
    mappe_share_service.register_download(db, share)

    org = get_organization_with_staff(db, share.org_id)
    org_name = org.name if org else ""
    pruefteil = org.pruefteil if org else ""

    tmp_path = pruefungsmappe_service.build_mappe_zip_to_file(
        db,
        share.org_id,
        qb_filter=None,
        org_name=org_name,
        pruefteil=pruefteil,
        org=org,
    )
    background_tasks.add_task(os.unlink, tmp_path)

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=None,  # public download — kein Login
        org_id=share.org_id,
        action="mappe.share_downloaded",
        entity_type="mappe_share",
        entity_id=share.id,
        ip_address=ip,
        user_agent=ua,
        payload={
            "recipient_email": share.recipient_email,
            "download_count": share.download_count,
        },
    )

    return FileResponse(
        tmp_path,
        media_type="application/zip",
        filename="pruefungsmappe.zip",
    )
