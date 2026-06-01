"""Pflicht-Delegation-Endpoints (Issue #260) — Pflicht an MA + Self-Service-Upload.

Endpoints
---------
Authentifiziert (Cookie-Session, Rolle inhaber|qmb fuer mutierende Calls):
* ``POST /api/delegations`` — Body {pflicht_id, mitarbeiter_id} -> {delegation_id, upload_link}
* ``GET  /api/delegations`` — Liste der Delegationen der Org (Filter ?status=offen)
* ``PUT  /api/delegations/{id}/bestaetigen`` — QMB bestaetigt Upload

Public (kein Auth — nur Token):
* ``GET  /api/delegations/upload/{token}`` — Meta-Daten (pflicht_titel, ma_name)
* ``POST /api/delegations/upload/{token}/file`` — Multipart, max 20 MB,
  Allowlist: PDF, JPG, PNG.

Tenant-Isolation
----------------
``ctx.org_id`` ist die EINZIGE Quelle fuer die org_id auf authentifizierten
Endpoints. Auf den Public-Endpoints ist der Token der Tenant-Anchor: die
``org_id`` wird aus der ``PflichtDelegation``-Zeile entnommen (nicht aus
Request-Daten).

Rollen
------
* ``POST /api/delegations``                  → inhaber, qmb
* ``GET  /api/delegations``                  → eingeloggt (alle Org-Rollen sehen)
* ``PUT  /api/delegations/{id}/bestaetigen`` → inhaber, qmb
* Public Endpoints: keine Authentifizierung — nur Token-Pruefung.
"""
from __future__ import annotations

import logging
from datetime import datetime

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.models.document import Document
from app.models.organization import Organization
from app.models.pflicht_delegation import PflichtDelegation
from app.models.staff_member import StaffMember
from app.services import audit_service, document_storage
from app.services import pflicht_delegation as delegation_service

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/delegations", tags=["delegations"])


# ── Schemas ──────────────────────────────────────────────────────────────────


class DelegationCreateRequest(BaseModel):
    pflicht_id: str = Field(..., min_length=1, max_length=120)
    mitarbeiter_id: int = Field(..., gt=0)


class DelegationCreateResponse(BaseModel):
    delegation_id: int
    upload_link: str


class DelegationRead(BaseModel):
    id: int
    pflicht_id: str
    mitarbeiter_id: int
    mitarbeiter_name: str
    status: str
    erstellt_am: datetime
    hochgeladen_am: datetime | None
    bestaetigt_am: datetime | None
    dokument_id: int | None


class DelegationConfirmRequest(BaseModel):
    dokument_id: int = Field(..., gt=0)


class PublicDelegationMeta(BaseModel):
    """Antwort auf den oeffentlichen GET ``/upload/{token}``-Endpoint.

    Bewusst MINIMAL — wir verraten dem unauthentifizierten Aufrufer NICHT
    die Org-ID, nicht die Mitarbeiter-ID, keine Daten ueber das Dokument.
    Nur was die MA fuer den Upload-Kontext braucht: Pflichttitel + ihren
    eigenen Namen (damit sie sicher ist, am richtigen Link zu sein).
    """
    pflicht_titel: str
    mitarbeiter_name: str


class PublicUploadResponse(BaseModel):
    delegation_id: int
    dokument_id: int
    status: str


# ── Helpers ──────────────────────────────────────────────────────────────────


# 20 MB Maximalgroesse fuer den Self-Service-Upload. Aufgrund der globalen
# BodySizeLimitMiddleware (25 MB) ist der Spielraum knapp — wir validieren
# zusaetzlich chunked, damit eine Datei knapp ueber 20 MB sauber mit 413
# abgelehnt wird und nicht erst von der Middleware (die liefert 413 ohne
# Detail-JSON).
_MAX_UPLOAD_BYTES = 20 * 1024 * 1024

_ALLOWED_MIMES = frozenset({
    "application/pdf",
    "image/jpeg",
    "image/jpg",   # mancher Browser sendet das
    "image/png",
})

_ALLOWED_EXTENSIONS = frozenset({".pdf", ".jpg", ".jpeg", ".png"})


# ── Magic-Byte-Validierung (Defense-in-Depth) ────────────────────────────────
#
# Wir prueffen nicht nur den vom Browser gemeldeten Content-Type und die
# Datei-Endung, sondern auch die echten Magic-Bytes am Anfang der Datei.
# Damit kann ein boeswilliger MA kein gespooftes Office-Makro-Dokument oder
# eine HTML-Datei mit JS unter dem Tarnnamen "nachweis.pdf" einschleusen, das
# spaeter im Browser eines QMB geoeffnet wird (Stored-XSS / Doc-Execution).
#
# Quelle der Magic-Bytes:
#   PDF: %PDF-          (0x25 50 44 46 2D)  — ASCII "%PDF-"
#   JPG: 0xFF 0xD8 0xFF (alle JPEG-Varianten beginnen so)
#   PNG: 0x89 P N G ...

_PDF_MAGIC = b"%PDF-"
_JPEG_MAGIC_PREFIX = b"\xff\xd8\xff"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _detect_signature_mime(raw: bytes) -> str | None:
    """Bestimmt MIME aus den ersten Bytes — None wenn unbekannt.

    Wir verlassen uns hier NICHT auf libmagic, weil libmagic in der
    Pflege-Domain teils nicht installiert ist (vgl. logo_sanitizer-Fallback).
    Die drei erlaubten Formate haben sehr deutliche Header — der
    Pure-Python-Check ist robust genug.
    """
    if not raw:
        return None
    if raw.startswith(_PDF_MAGIC):
        return "application/pdf"
    if raw.startswith(_JPEG_MAGIC_PREFIX):
        return "image/jpeg"
    if raw.startswith(_PNG_MAGIC):
        return "image/png"
    return None


def _cross_check_signature(
    *, declared_mime: str, suffix: str, raw: bytes,
) -> None:
    """Wirft 415, wenn Magic-Bytes nicht zum deklarierten MIME passen.

    Wir akzeptieren JPG-Subvarianten (image/jpg ≡ image/jpeg) und ignorieren
    Suffix-Varianten beim Cross-Check — Suffix wird vorher schon gegen die
    Allowlist gepruegt.
    """
    real = _detect_signature_mime(raw)
    if real is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                "Dateiinhalt entspricht keinem erlaubten Format "
                "(PDF, JPG, PNG)."
            ),
        )

    # JPEG-Synonym normalisieren
    norm_declared = (
        "image/jpeg" if declared_mime == "image/jpg" else declared_mime
    )
    if real != norm_declared:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Dateiinhalt ({real}) widerspricht dem gemeldeten Content-Type "
                f"({declared_mime}) — Upload abgelehnt."
            ),
        )

    # Zusaetzlich: Suffix muss zu echtem MIME passen, sonst ".pdf"-Spoof als JPG.
    expected_suffixes: dict[str, frozenset[str]] = {
        "application/pdf": frozenset({".pdf"}),
        "image/jpeg": frozenset({".jpg", ".jpeg"}),
        "image/png": frozenset({".png"}),
    }
    if suffix not in expected_suffixes.get(real, frozenset()):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Dateiendung {suffix!r} passt nicht zum echten Inhaltstyp "
                f"({real})."
            ),
        )


def _pflicht_titel(pflicht_id: str) -> str:
    """Resolved den Pflicht-Titel aus dem Atlas (falls vorhanden).

    Faellt zurueck auf die Pflicht-ID, wenn der Atlas nicht geladen oder die
    ID dort nicht bekannt ist — die MA sieht dann statt eines Titels die
    technische ID, das ist ein akzeptabler Fallback.
    """
    try:
        from app.main import app

        repo = getattr(app.state, "atlas_repo", None)
        if repo is None:
            return pflicht_id
        for p in repo.pflichten:
            if getattr(p, "id", None) == pflicht_id:
                return getattr(p, "titel", None) or pflicht_id
    except Exception:
        # Atlas ist optional — Crash darf den Public-Endpoint nicht abreissen
        pass
    return pflicht_id


def _to_read(db: Session, row: PflichtDelegation) -> DelegationRead:
    sm = (
        db.query(StaffMember)
        .filter(StaffMember.id == row.mitarbeiter_id)
        .one_or_none()
    )
    name = sm.full_name if sm is not None else "(unbekannt)"
    return DelegationRead(
        id=row.id,
        pflicht_id=row.pflicht_id,
        mitarbeiter_id=row.mitarbeiter_id,
        mitarbeiter_name=name,
        status=row.status,
        erstellt_am=row.erstellt_am,
        hochgeladen_am=row.hochgeladen_am,
        bestaetigt_am=row.bestaetigt_am,
        dokument_id=row.dokument_id,
    )


# ── Authentifizierte Endpoints ───────────────────────────────────────────────


@router.post(
    "",
    response_model=DelegationCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_delegation(
    payload: DelegationCreateRequest,
    background_tasks: BackgroundTasks,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Erstellt eine neue Pflicht-Delegation und versendet den Self-Service-Link.

    Rollen-Gate: ``inhaber`` oder ``qmb``. Pflegekraefte koennen NICHT
    delegieren.

    Mail-Versand laeuft als Background-Task — auch wenn SMTP nicht
    konfiguriert ist, schlaegt der Request nicht fehl (die Delegation steht,
    QMB kann den Link manuell teilen).
    """
    try:
        result = delegation_service.create_delegation(
            db,
            org_id=ctx.org_id,
            pflicht_id=payload.pflicht_id,
            mitarbeiter_id=payload.mitarbeiter_id,
            created_by=ctx.user.id,
        )
    except delegation_service.DelegationError as exc:
        code = str(exc)
        if code == "mitarbeiter_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mitarbeiter:in nicht gefunden",
            ) from exc
        if code == "pflicht_id_empty":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="pflicht_id darf nicht leer sein",
            ) from exc
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=code) from exc

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="delegation.create",
        entity_type="pflicht_delegation",
        entity_id=result.delegation.id,
        payload={
            "pflicht_id": payload.pflicht_id,
            "mitarbeiter_id": payload.mitarbeiter_id,
        },
    )

    # Mail-Versand best-effort
    sm = (
        db.query(StaffMember)
        .filter(StaffMember.id == payload.mitarbeiter_id)
        .one_or_none()
    )
    org = (
        db.query(Organization)
        .filter(Organization.id == ctx.org_id)
        .one_or_none()
    )
    if sm is not None and sm.email and org is not None:
        background_tasks.add_task(
            delegation_service.send_invite_email,
            to=sm.email,
            mitarbeiter_name=sm.full_name,
            org_name=org.name,
            pflicht_titel=_pflicht_titel(payload.pflicht_id),
            upload_link=result.upload_link,
        )

    return DelegationCreateResponse(
        delegation_id=result.delegation.id,
        upload_link=result.upload_link,
    )


@router.get("", response_model=list[DelegationRead])
def list_delegations(
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Listet Delegationen der eigenen Org. Optional Status-Filter."""
    if status_filter is not None and status_filter not in {
        "offen", "hochgeladen", "bestaetigt",
    }:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ungueltiger status-Filter",
        )
    rows = delegation_service.list_delegations(
        db, org_id=ctx.org_id, status_filter=status_filter,
    )
    return [_to_read(db, r) for r in rows]


@router.put("/{delegation_id}/bestaetigen", response_model=DelegationRead)
def confirm_delegation(
    delegation_id: int,
    payload: DelegationConfirmRequest = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """QMB bestaetigt einen Upload — Status -> ``bestaetigt``.

    Pruefung: ``dokument_id`` MUSS in derselben Org liegen (sonst 404). Damit
    kann ein QMB der Org A nicht aus Versehen (oder boeswillig) ein Dokument
    der Org B referenzieren.
    """
    doc = (
        db.query(Document)
        .filter(
            Document.id == payload.dokument_id,
            Document.org_id == ctx.org_id,
            Document.deleted_at.is_(None),
        )
        .one_or_none()
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dokument nicht gefunden",
        )

    try:
        row = delegation_service.confirm_upload(
            db,
            delegation_id=delegation_id,
            org_id=ctx.org_id,
            dokument_id=payload.dokument_id,
            qmb_user_id=ctx.user.id,
        )
    except delegation_service.DelegationError as exc:
        code = str(exc)
        if code == "delegation_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Delegation nicht gefunden",
            ) from exc
        if code == "delegation_already_confirmed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Delegation bereits bestaetigt",
            ) from exc
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=code) from exc

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="delegation.confirm",
        entity_type="pflicht_delegation",
        entity_id=row.id,
        payload={"dokument_id": payload.dokument_id},
    )
    return _to_read(db, row)


# ── Public Token-Endpoints (KEIN Auth) ───────────────────────────────────────


@router.get("/upload/{token}", response_model=PublicDelegationMeta)
@limiter.limit("30/minute")
def public_get_meta(
    request: Request,
    token: str,
    db: Session = Depends(get_db),
):
    """Liefert minimale Meta-Daten fuer den Upload-Flow.

    Token-Validierung: Format (32 hex), Existenz, Alter (<14 Tage), Status.
    Bei jeder Fehlbedingung: 404 (existenz-verbergend — wir verraten nicht,
    ob ein Token *jemals* existiert hat).

    Rate-Limit
    ----------
    Dedizierter Per-IP-Endpoint-Limit (30/min). Das globale 240/min/IP-Limit
    gilt fuer ALLE Endpoints — ein Brute-Force-Angreifer koennte sich also
    bis zu 240 Token-Guesses pro Minute leisten, ohne dass andere Endpoints
    der gleichen IP zur Rate-Bremse beitragen. Hier kappen wir das Token-
    Surface gesondert.
    """
    delegation = delegation_service.resolve_by_token(db, token)
    if delegation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link ungueltig oder abgelaufen",
        )

    sm = (
        db.query(StaffMember)
        .filter(StaffMember.id == delegation.mitarbeiter_id)
        .one_or_none()
    )
    name = sm.full_name if sm is not None else "Mitarbeiter:in"
    return PublicDelegationMeta(
        pflicht_titel=_pflicht_titel(delegation.pflicht_id),
        mitarbeiter_name=name,
    )


@router.post(
    "/upload/{token}/file",
    response_model=PublicUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("30/minute")
async def public_upload_file(
    request: Request,
    token: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Public Upload-Endpoint — kein Login, nur Token.

    Validierungen
    -------------
    * Token gueltig (Format/Alter/Status) — sonst 404.
    * MIME in Allowlist (PDF, JPG, PNG) — sonst 415.
    * Magic-Bytes der Datei stimmen mit MIME ueberein — sonst 415.
    * Dateigroesse <= 20 MB — sonst 413.
    * Datei nicht leer — sonst 400.

    Defense-in-Depth
    ----------------
    Wir verlassen uns NICHT auf den vom Browser gemeldeten Content-Type
    allein (der ist client-controlled). Nach dem chunked-Read pruefen wir
    die echten Magic-Bytes des Dateiinhalts und brechen ab, wenn z.B. eine
    ".pdf"-Datei in Wahrheit ein HTML-Dokument ist (Stored-XSS-Vektor, wenn
    sie spaeter vom QMB im Browser geoeffnet wird).

    Rate-Limit
    ----------
    Dedizierter Per-IP-Endpoint-Limit (30/min). Schuetzt Token-Surface
    unabhaengig vom globalen 240/min/IP-Limit.

    Das Dokument wird im Storage der ``org_id`` der Delegation abgelegt
    (NIE aus dem Request abgeleitet). Status der Delegation wechselt auf
    ``hochgeladen``; ``dokument_id`` wird gesetzt.
    """
    delegation = delegation_service.resolve_by_token(db, token)
    if delegation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link ungueltig oder abgelaufen",
        )

    # MIME-Check (Browser-Variationen tolerieren)
    content_type = (file.content_type or "").lower().strip()
    if content_type not in _ALLOWED_MIMES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Nur PDF, JPG oder PNG erlaubt",
        )

    # Dateiendung gegen Allowlist pruefen — verhindert "image/jpeg" mit
    # .exe-Endung als Spoof. Doppelendungen wie .pdf.exe greifen weiterhin.
    filename = file.filename or "upload"
    suffix = ""
    if "." in filename:
        suffix = "." + filename.rsplit(".", 1)[-1].lower()
    if suffix not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Dateiendung muss .pdf, .jpg, .jpeg oder .png sein",
        )

    # Chunked-Read mit harter Groessengrenze. UploadFile.read() lese in den
    # Speicher — wir lesen in 64 kB-Bloecken und brechen ab, sobald >20 MB.
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Datei zu gross — max. 20 MB",
            )
        chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Leerer Upload",
        )

    # Magic-Byte-Cross-Check: Browser-gemeldeter Content-Type und Endung muessen
    # zum echten Datei-Header passen. Verhindert das Einschleusen von HTML/JS
    # oder Office-Makros unter dem Deckmantel ".pdf"/".png" — diese koennten
    # sonst spaeter im QMB-Browser oder in einem Mappe-Snapshot ausgefuehrt
    # werden (logo_sanitizer.py macht das fuer Logo-Uploads bereits vor).
    _cross_check_signature(
        declared_mime=content_type, suffix=suffix, raw=data,
    )

    # Storage-Write — org_id ist die der Delegation, NICHT aus dem Request
    storage_key, sha256, size = document_storage.save(
        delegation.org_id, filename, data,
    )

    doc = Document(
        org_id=delegation.org_id,
        doc_type="sonstiges",
        title=f"Nachweis: {_pflicht_titel(delegation.pflicht_id)}",
        original_filename=filename,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=size,
        sha256=sha256,
        uploaded_by_user_id=None,  # MA hat keinen User-Account
        status="entwurf",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    delegation_service.mark_uploaded(
        db, delegation=delegation, dokument_id=doc.id,
    )

    # Audit ohne user_id (kein Login). Der ``org_id``-Eintrag macht den Vorgang
    # spaeter im QMB-Audit-View sichtbar.
    audit_service.log(
        db,
        user_id=None,
        org_id=delegation.org_id,
        action="delegation.public_upload",
        entity_type="pflicht_delegation",
        entity_id=delegation.id,
        payload={
            "dokument_id": doc.id,
            "size_bytes": size,
            "content_type": content_type,
        },
    )

    return PublicUploadResponse(
        delegation_id=delegation.id,
        dokument_id=doc.id,
        status=delegation.status,
    )
