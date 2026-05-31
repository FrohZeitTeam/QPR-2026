"""Mappen-Soll-Coverage-API (Phase 1) + 1-Klick-MD-Versand (Issue #231).

Liefert die Soll-Ist-Abdeckung der Prüfungsmappe und stellt den signierten
7-Tage-Download-Link bereit, mit dem Inhaber die Mappe direkt an den
Medizinischen Dienst verschicken können (statt sie selbst per Mail
weiterzuleiten).

Issue #240 (Hansen R13-4): drei zusätzliche Sicherheitsschichten gegen
Tippfehler-Leaks von Patientendaten:
  * Domain-Allowlist für bekannte MD/IKK-Domains
  * Two-Step-Confirm-Token bei nicht-trusted Empfängern
  * Versand-Status sichtbar machen (kein stilles Schlucken mehr)
"""

from __future__ import annotations

import os
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, Response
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
    mappe_preview_cache,
    mappe_share_service,
    mappe_slots,
    org_service,
    pruefungsmappe_service,
)
from app.services.mappe_share_service import (
    ShareExpiredError,
    ShareNotConfirmedError,
)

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


# ─── Live-PDF-Vorschau (Issue #271) ──────────────────────────────────────────


@router.get("/preview-pdf")
def get_preview_pdf(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Streamt die aktuelle Gesamtmappe als PDF (Cover + TOC + alle Belege).

    Verwendung: Live-Iframe-Vorschau im Cockpit-Mappen-Editor. Reorder/Edit-
    Aktionen am Editor feuern ein Window-CustomEvent, das Frontend re-fetcht
    den Endpoint → Inhaber sieht sofort die Wirkung.

    Performance-Schutz:
      * In-Memory-Cache (TTL 120 s) keyed auf ``(org_id, items-state-hash)``;
        unveränderter Mappe-Zustand kostet keinen Re-Build.
      * Rate-Limit max 10 Builds/Stunde/Org auf Cache-Misses — verhindert
        teure Render-Stürme bei pathologischem Klick-Spam.

    Tenant-Isolation: ``ctx.org_id`` ist die einzige Quelle der Wahrheit für
    die Auswahl der Dokumente — kein Query/Body/Path-Parameter, also kein
    Org-Override per URL möglich.

    ``watermark=False``: die Vorschau zeigt das echte Dokument ohne Banner
    (Demo-Tarif-Wasserzeichen auf generierten Belegen bleibt davon unberührt
    — das ist Tarif-Logik, kein Vorschau-Marker).
    """
    docs = document_repository.list_docs(db, ctx.org_id)
    state_hash = mappe_preview_cache.compute_items_state_hash(docs)

    cached = mappe_preview_cache.get_cached(ctx.org_id, state_hash)
    if cached is not None:
        return Response(
            content=cached,
            media_type="application/pdf",
            headers={
                "Cache-Control": "private, max-age=0, must-revalidate",
                "X-Mappe-Preview-Cache": "hit",
            },
        )

    if not mappe_preview_cache.check_rate_limit(ctx.org_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Zu viele PDF-Vorschauen in der letzten Stunde. "
                "Bitte später erneut versuchen."
            ),
        )

    org = get_organization_with_staff(db, ctx.org_id)
    org_name = org.name if org else ""
    pruefteil = org.pruefteil if org else ""

    tmp_path = pruefungsmappe_service.build_mappe_pdf_to_file(
        db,
        ctx.org_id,
        qb_filter=None,
        org_name=org_name,
        pruefteil=pruefteil,
        org=org,
    )
    try:
        with open(tmp_path, "rb") as fh:
            pdf_bytes = fh.read()
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    mappe_preview_cache.put_cached(ctx.org_id, state_hash, pdf_bytes)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Cache-Control": "private, max-age=0, must-revalidate",
            "X-Mappe-Preview-Cache": "miss",
        },
    )


# ─── Share-Endpoints (Issue #231 + #240) ─────────────────────────────────────


class MappeShareCreateRequest(BaseModel):
    """E-Mail-Adresse des MD-Empfängers."""

    recipient_email: EmailStr = Field(..., description="E-Mail-Adresse des MD-Prüfers")


class MappeShareResponse(BaseModel):
    """UI-Repräsentation eines Shares — inkl. Status für Listenansicht.

    ``share_url`` ist nur gesetzt, wenn ein vollwertiges ``signed_token``
    existiert (also: trusted Empfänger ODER nicht-trusted **nach** Confirm-
    Klick). Für nicht-trusted/pending_confirm bleibt das Feld bewusst leer,
    damit kein Inhaber den Link einfach aus dem UI kopiert und manuell
    versendet — dann wäre der Allowlist-Schutz umgangen.
    """

    id: int
    recipient_email: str
    expires_at: str
    created_at: str
    download_count: int
    downloaded_at_first: str | None
    downloaded_at_last: str | None
    revoked_at: str | None
    recipient_confirmed_at: str | None
    status: str
    is_trusted_domain: bool
    share_url: str | None
    email_sent_at: str | None
    email_failed_at: str | None
    email_error: str | None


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


def _build_confirm_url(token: str) -> str:
    """URL zum Two-Step-Confirm. Bewusst auf den Backend-Pfad — der Klick
    setzt direkt ``recipient_confirmed_at`` und löst die Download-Mail aus,
    ohne dass das Frontend dafür eine eigene Seite braucht.
    """
    base = (settings.frontend_base_url or "").rstrip("/")
    if base:
        # Frontend-Route landet auf /mappe-share/confirm/{token} und ruft
        # ihrerseits die Backend-API — in der Erstauslieferung verzichten
        # wir auf die Frontend-Seite und gehen direkt auf den Backend-Pfad.
        return f"{base}/api/mappe/share/confirm/{token}"
    return f"/api/mappe/share/confirm/{token}"


def _to_response(share, share_url: str | None = None) -> MappeShareResponse:
    if share_url is None and share.signed_token:
        share_url = _build_share_url(share.signed_token)
    return MappeShareResponse(
        id=share.id,
        recipient_email=share.recipient_email,
        expires_at=share.expires_at.isoformat(),
        created_at=share.created_at.isoformat(),
        download_count=share.download_count or 0,
        downloaded_at_first=share.downloaded_at_first.isoformat() if share.downloaded_at_first else None,
        downloaded_at_last=share.downloaded_at_last.isoformat() if share.downloaded_at_last else None,
        revoked_at=share.revoked_at.isoformat() if share.revoked_at else None,
        recipient_confirmed_at=share.recipient_confirmed_at.isoformat() if share.recipient_confirmed_at else None,
        status=mappe_share_service.derive_status(share),
        is_trusted_domain=mappe_share_service.is_trusted_recipient(share.recipient_email),
        share_url=share_url,
        email_sent_at=share.email_sent_at.isoformat() if share.email_sent_at else None,
        email_failed_at=share.email_failed_at.isoformat() if share.email_failed_at else None,
        email_error=share.email_error,
    )


def _send_share_email_bg(
    *,
    share_id: int,
    to: str,
    org_name: str,
    download_url: str,
    expires_at,
    sender_name: str | None,
) -> None:
    """BG-Task: finale Download-Mail an trusted Empfänger / nach Confirm.

    Schluckt Exceptions **nicht** stillschweigend — der Wrapper
    ``send_with_status`` schreibt Erfolg oder Fehler an den Share-Datensatz,
    damit der Inhaber im UI sieht, ob die Mail wirklich rausging.

    Eigene Session, da BG-Task außerhalb des Request-Scopes läuft. Ein
    äußeres try/except sorgt dafür, dass selbst ein DB-Initialisierungs-
    Fehler im BG-Worker nicht durchschlägt — der Worker darf nicht crashen.
    """
    from app.db.session import SessionLocal

    db = None
    try:
        db = SessionLocal()
        share = db.get(MappeShare, share_id)
        if share is None:
            return
        mappe_share_service.send_with_status(
            db,
            share,
            lambda: email_service.send_mappe_share(
                to=to,
                org_name=org_name,
                download_url=download_url,
                expires_at=expires_at,
                sender_name=sender_name,
            ),
        )
    except Exception:  # noqa: BLE001 — BG darf nicht crashen
        pass
    finally:
        if db is not None:
            db.close()


def _send_confirm_email_bg(
    *,
    share_id: int,
    to: str,
    org_name: str,
    confirm_url: str,
    expires_at,
    sender_name: str | None,
) -> None:
    """BG-Task: Two-Step-Confirm-Mail an nicht-trusted Empfänger.

    Versendet KEINEN Download-Link, sondern nur den Confirm-Link. Der echte
    Download-Mail-Versand passiert erst nach Confirm-Klick.
    """
    from app.db.session import SessionLocal

    db = None
    try:
        db = SessionLocal()
        share = db.get(MappeShare, share_id)
        if share is None:
            return
        mappe_share_service.send_with_status(
            db,
            share,
            lambda: email_service.send_mappe_share_confirm(
                to=to,
                org_name=org_name,
                confirm_url=confirm_url,
                expires_at=expires_at,
                sender_name=sender_name,
            ),
        )
    except Exception:  # noqa: BLE001 — BG darf nicht crashen
        pass
    finally:
        if db is not None:
            db.close()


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

    Sicherheits-Flow seit Issue #240:
      * Trusted Empfänger (Allowlist) → sofort vollwertiges Download-Token,
        Mail mit Download-Link.
      * Nicht-trusted Empfänger → ``signed_token`` bleibt leer, stattdessen
        ``confirm_token`` + Confirm-Mail. Erst nach Klick wird das eigentliche
        Token generiert und die Download-Mail versendet.

    Versand erfolgt asynchron via BackgroundTasks, damit der UI-Klick auch bei
    langsamer SMTP-Antwort schnell zurückkommt. Versand-Status (Erfolg/Fehler)
    landet jetzt sichtbar am Share-Datensatz (vorher: stumm geschluckt).
    """
    recipient = str(payload.recipient_email)
    share = mappe_share_service.create_share(
        db,
        org_id=ctx.org_id,
        recipient_email=recipient,
        created_by_user_id=ctx.user.id,
    )

    sender_name = " ".join(
        part for part in (ctx.user.first_name, ctx.user.last_name) if part
    ).strip() or None
    org = get_organization_by_id(db, ctx.org_id)
    org_name = org.name if org else ""

    trusted = mappe_share_service.is_trusted_recipient(share.recipient_email)
    if trusted:
        # Direkter Versand der vollwertigen Download-Mail.
        download_url = _build_share_url(share.signed_token)
        background_tasks.add_task(
            _send_share_email_bg,
            share_id=share.id,
            to=share.recipient_email,
            org_name=org_name,
            download_url=download_url,
            expires_at=share.expires_at,
            sender_name=sender_name,
        )
        audit_action = "mappe.share_created"
    else:
        # Two-Step-Confirm: erst Bestätigungs-Mail, kein Download-Link enthalten.
        confirm_url = _build_confirm_url(share.confirm_token)
        background_tasks.add_task(
            _send_confirm_email_bg,
            share_id=share.id,
            to=share.recipient_email,
            org_name=org_name,
            confirm_url=confirm_url,
            expires_at=share.expires_at,
            sender_name=sender_name,
        )
        audit_action = "mappe.share_pending_confirm"

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action=audit_action,
        entity_type="mappe_share",
        entity_id=share.id,
        ip_address=ip,
        user_agent=ua,
        payload={
            "recipient_email": share.recipient_email,
            "expires_at": share.expires_at.isoformat(),
            "trusted_domain": trusted,
        },
    )

    return _to_response(share)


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


@router.get("/share/confirm/{confirm_token}")
def confirm_mappe_share(
    confirm_token: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """PUBLIC Endpoint — der nicht-trusted Empfänger bestätigt per Klick,
    dass er der berechtigte Adressat ist (Issue #240).

    Effekt:
      * setzt ``recipient_confirmed_at = now()``
      * generiert das eigentliche ``signed_token`` (falls noch nicht da)
      * triggert den BG-Versand der finalen Download-Mail

    Idempotent: ein zweiter Klick auf den gleichen Link liefert dieselbe
    Bestätigung zurück, ohne neue Mail zu versenden.
    """
    try:
        share = mappe_share_service.confirm_share(db, confirm_token)
    except ShareExpiredError as exc:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail=str(exc))
    except ValueError:
        raise HTTPException(status_code=404, detail="Confirm-Link nicht gefunden")

    # Nur beim **ersten** Confirm-Klick die Download-Mail anstoßen — sonst
    # spammt jeder Reload des Confirm-Links den Empfänger.
    already_sent_download_mail = share.email_sent_at is not None and share.signed_token is not None
    if not already_sent_download_mail:
        download_url = _build_share_url(share.signed_token)
        org = get_organization_by_id(db, share.org_id)
        org_name = org.name if org else ""
        background_tasks.add_task(
            _send_share_email_bg,
            share_id=share.id,
            to=share.recipient_email,
            org_name=org_name,
            download_url=download_url,
            expires_at=share.expires_at,
            sender_name=None,
        )

    ip, ua = _client_meta(request)
    audit_service.log(
        db,
        user_id=None,  # Public Confirm — kein Login
        org_id=share.org_id,
        action="mappe.share_confirmed",
        entity_type="mappe_share",
        entity_id=share.id,
        ip_address=ip,
        user_agent=ua,
        payload={"recipient_email": share.recipient_email},
    )

    return {
        "confirmed": True,
        "message": (
            "Danke. Wir senden Ihnen jetzt eine zweite E-Mail mit dem "
            "eigentlichen Download-Link für die Prüfungsmappe."
        ),
    }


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
      - Confirm fehlt (Issue #240) → 403 mit Hinweis auf Confirm-Mail

    Audit (mit IP/UA): ``mappe.share_downloaded`` — wichtiger Trust-Signal für
    den Inhaber („Der MD hat um 14:32 Uhr geöffnet").
    """
    try:
        share = mappe_share_service.validate_token(db, token)
    except ShareExpiredError as exc:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail=str(exc))
    except ShareNotConfirmedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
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
