"""Dokument-Endpunkte — prefix /api/documents."""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.repositories import document_repository
from app.repositories.organization_repository import get_organization_by_id
from app.schemas.document import (
    DOC_TYPES,
    QB_KEYS,
    DocumentResponse,
    DocumentUpdateRequest,
    MappeRequest,
)
from app.services import document_service, pruefungsmappe_service

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _content_disposition(filename: str) -> str:
    """RFC-5987-konformer Content-Disposition-Header — robust gegen Umlaute/
    Nicht-ASCII (sonst Header-Encoding-Fehler im ASGI-Server)."""
    ascii_fallback = filename.encode("ascii", "ignore").decode("ascii") or "download"
    return f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{quote(filename)}"


def _req_meta(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


# ─── LIST ───────────────────────────────────────────────────────────────────


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    qb_key: str | None = Query(default=None),
    doc_type: str | None = Query(default=None),
    expiring: bool = Query(default=False, description="Nur Dokumente, die in 90 Tagen ablaufen"),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    from app.repositories.document_repository import _QB_KEY_UNSET

    expiring_before: date | None = None
    if expiring:
        expiring_before = date.today() + timedelta(days=90)

    # qb_key-Query-Parameter: wenn angegeben → Filter; wenn nicht angegeben → alle
    qb_key_arg = qb_key if qb_key is not None else _QB_KEY_UNSET

    return document_repository.list_docs(
        db,
        ctx.org_id,
        qb_key=qb_key_arg,
        doc_type=doc_type,
        expiring_before=expiring_before,
    )


# ─── UPLOAD ─────────────────────────────────────────────────────────────────


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def upload_document(
    request: Request,
    file: UploadFile,
    title: Annotated[str, Form()],
    doc_type: Annotated[str, Form()],
    qb_key: Annotated[str | None, Form()] = None,
    valid_from: Annotated[str | None, Form()] = None,
    valid_until: Annotated[str | None, Form()] = None,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)

    # Enum-Werte validieren, bevor sie den DB-CheckConstraint treffen (sonst 500).
    if doc_type not in DOC_TYPES:
        raise HTTPException(status_code=422, detail=f"Ungültiger doc_type. Erlaubt: {', '.join(DOC_TYPES)}")
    if qb_key and qb_key not in QB_KEYS:
        raise HTTPException(status_code=422, detail=f"Ungültiger qb_key. Erlaubt: {', '.join(QB_KEYS)}")

    data = await file.read()

    vf: date | None = None
    vu: date | None = None
    if valid_from:
        try:
            vf = date.fromisoformat(valid_from)
        except ValueError:
            raise HTTPException(status_code=422, detail="valid_from: ungültiges Datum (ISO 8601 erwartet)")
    if valid_until:
        try:
            vu = date.fromisoformat(valid_until)
        except ValueError:
            raise HTTPException(status_code=422, detail="valid_until: ungültiges Datum (ISO 8601 erwartet)")

    if vf is not None and vu is not None and vu < vf:
        raise HTTPException(status_code=422, detail="valid_until darf nicht vor valid_from liegen")

    content_type = file.content_type or "application/octet-stream"

    return document_service.upload_document(
        db,
        org_id=ctx.org_id,
        uploaded_by_user_id=ctx.user.id,
        filename=file.filename or "upload",
        content_type=content_type,
        data=data,
        title=title,
        doc_type=doc_type,
        qb_key=qb_key or None,
        valid_from=vf,
        valid_until=vu,
        ip_address=ip,
        user_agent=ua,
    )


# ─── GET METADATA ───────────────────────────────────────────────────────────


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")
    return doc


# ─── DOWNLOAD ───────────────────────────────────────────────────────────────


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")

    from app.services import document_storage

    try:
        stream = document_storage.open_stream(doc.storage_key)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht mehr im Storage vorhanden",
        )

    headers = {
        "Content-Disposition": _content_disposition(doc.original_filename),
        "Content-Length": str(doc.size_bytes),
    }
    return StreamingResponse(stream, media_type=doc.content_type, headers=headers)


# ─── PATCH (Metadaten) ───────────────────────────────────────────────────────


@router.patch("/{doc_id}", response_model=DocumentResponse)
def patch_document(
    doc_id: int,
    payload: DocumentUpdateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    # Nur explizit gesetzte Felder aus der Payload weitergeben (model_fields_set).
    # So wird doc_type nicht auf None gesetzt, wenn es nicht im PATCH-Body war.
    fields = {
        k: v for k, v in payload.model_dump().items()
        if k in payload.model_fields_set
    }
    return document_service.update_document(
        db,
        org_id=ctx.org_id,
        doc_id=doc_id,
        actor_user_id=ctx.user.id,
        fields=fields,
        ip_address=ip,
        user_agent=ua,
    )


# ─── DELETE ─────────────────────────────────────────────────────────────────


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: int,
    request: Request,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)
    document_service.delete_document(
        db,
        org_id=ctx.org_id,
        doc_id=doc_id,
        actor_user_id=ctx.user.id,
        ip_address=ip,
        user_agent=ua,
    )
    return None


# ─── PRÜFUNGSMAPPE ──────────────────────────────────────────────────────────


@router.post("/mappe.zip")
@limiter.limit("5/minute")
def generate_mappe(
    payload: MappeRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    # Org-Daten für Deckblatt laden
    org = get_organization_by_id(db, ctx.org_id)
    org_name = org.name if org else ""
    pruefteil = org.pruefteil if org else ""

    # ZIP in tempfile schreiben (nicht als bytes im RAM halten)
    tmp_path = pruefungsmappe_service.build_mappe_zip_to_file(
        db,
        ctx.org_id,
        qb_filter=payload.qb_filter,
        org_name=org_name,
        pruefteil=pruefteil,
    )

    # Tempfile nach dem Senden löschen
    background_tasks.add_task(os.unlink, tmp_path)

    return FileResponse(
        tmp_path,
        media_type="application/zip",
        filename="pruefungsmappe.zip",
    )
