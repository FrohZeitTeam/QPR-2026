"""Dokument-Endpunkte — prefix /api/documents."""

from __future__ import annotations

import io
import logging
import mimetypes
import os
import zipfile
from datetime import date, timedelta
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Body, Depends, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy.orm import Session

from app.core.auth import (
    CurrentContext,
    get_current_context,
    require_usable_org,
    require_verified_email,
)
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.repositories import document_repository
from app.repositories.organization_repository import (
    get_organization_by_id,
    get_organization_with_staff,
)
from app.schemas.document import (
    DOC_TYPES,
    QB_KEYS,
    DocumentNewVersionRequest,
    DocumentRejectRequest,
    DocumentReleaseRequest,
    DocumentResponse,
    DocumentUpdateRequest,
    MappeRequest,
)
from app.services import document_lifecycle, document_service, pdf_preview_cache, preview_cache, pruefungsmappe_service
from app.services.document_generator import (
    _build_context,
    get_template,
    org_is_demo,
    render_docx,
    render_pdf,
    render_preview_page_count,
    render_preview_page_png,
)

router = APIRouter(prefix="/api/documents", tags=["documents"])
_logger = logging.getLogger("app.documents")

# Max Größe pro entpacktem ZIP-Member (Schutz vor Zip-Bomben).
_ZIP_MEMBER_MAX_BYTES = 50 * 1024 * 1024  # 50 MB
# Hidden/Junk-Präfixe, die wir beim Entpacken überspringen.
_ZIP_SKIP_PREFIXES = ("__MACOSX", ".")


def _zip_member_is_skippable(name: str) -> bool:
    """True, wenn das ZIP-Member ignoriert werden soll (Path-Traversal, Hidden,
    Verzeichnisse). Bewusst defensiv: bei Mehrdeutigkeit lieber skippen."""
    if not name:
        return True
    # Verzeichnis-Einträge im ZIP enden auf "/" — überspringen, der Inhalt
    # kommt als eigene Member-Einträge.
    if name.endswith("/"):
        return True
    # Path-Traversal: absolute Pfade, ".." Segmente, Windows-Drives.
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or ".." in normalized.split("/"):
        return True
    if len(normalized) >= 2 and normalized[1] == ":":
        return True
    # Hidden / OS-Junk (__MACOSX, .DS_Store, …) — auch in Unterordnern.
    parts = normalized.split("/")
    for part in parts:
        if part.startswith(_ZIP_SKIP_PREFIXES):
            return True
    return False


def _guess_content_type(filename: str) -> str:
    """Heuristik: MIME-Typ aus Dateinamen ableiten (für entpackte ZIP-Member)."""
    ctype, _ = mimetypes.guess_type(filename)
    return ctype or "application/octet-stream"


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
    slot_key: Annotated[str | None, Form()] = None,
    ctx: CurrentContext = Depends(require_verified_email),
    db: Session = Depends(get_db),
):
    ip, ua = _req_meta(request)

    # Enum-Werte validieren, bevor sie den DB-CheckConstraint treffen (sonst 500).
    if doc_type not in DOC_TYPES:
        raise HTTPException(status_code=422, detail=f"Ungültiger doc_type. Erlaubt: {', '.join(DOC_TYPES)}")
    if qb_key and qb_key not in QB_KEYS:
        raise HTTPException(status_code=422, detail=f"Ungültiger qb_key. Erlaubt: {', '.join(QB_KEYS)}")
    # Slot-Bindung optional: gegen den Katalog validieren; qb_key/doc_type bei Bedarf
    # aus dem Slot ableiten (Nutzer-Override bleibt erlaubt).
    if slot_key:
        from app.services import mappe_slots
        slot = mappe_slots.get_slot(slot_key)
        if slot is None:
            raise HTTPException(status_code=422, detail=f"Unbekannter slot_key: {slot_key}")
        if not qb_key:
            qb_key = slot.qb_key

    data = await file.read()

    vf: date | None = None
    vu: date | None = None
    if valid_from:
        try:
            vf = date.fromisoformat(valid_from)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="valid_from: ungültiges Datum (ISO 8601 erwartet)") from exc
    if valid_until:
        try:
            vu = date.fromisoformat(valid_until)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="valid_until: ungültiges Datum (ISO 8601 erwartet)") from exc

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
        slot_key=slot_key or None,
        ip_address=ip,
        user_agent=ua,
    )


# ─── BATCH-UPLOAD (Bündel mehrerer eigener Dokumente) ───────────────────────


@router.post("/batch", status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def upload_documents_batch(
    request: Request,
    files: list[UploadFile],
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    """Mehrere Dateien auf einmal hochladen (Onboarding von Bestandsdokumenten).

    Pro Datei wird doc_type/qb_key/slot_key per Dateinamen-Heuristik vorgeschlagen.
    Liefert je Datei das Ergebnis (erstelltes Dokument oder Fehler) zurück, ohne
    den ganzen Batch bei einem Einzelfehler abzubrechen.
    """
    ip, ua = _req_meta(request)
    results: list[dict] = []

    def _process_single(
        *,
        filename: str,
        content_type: str,
        data: bytes,
        source: str,
    ) -> None:
        """Verarbeitet eine einzelne Datei (direkt hochgeladen oder aus ZIP)
        und hängt das Ergebnis an `results` an. Fehler werden abgefangen,
        damit ein Einzelfehler den Batch nicht abbricht."""
        try:
            slot = document_service.guess_slot_for_filename(filename)
            doc = document_service.upload_document(
                db,
                org_id=ctx.org_id,
                uploaded_by_user_id=ctx.user.id,
                filename=filename,
                content_type=content_type or "application/octet-stream",
                data=data,
                title=os.path.splitext(filename)[0][:255] or "Dokument",
                doc_type=(slot.accepts_doc_types[0] if slot and slot.accepts_doc_types else "sonstiges"),
                qb_key=slot.qb_key if slot else None,
                slot_key=slot.slot_key if slot else None,
                ip_address=ip,
                user_agent=ua,
            )
            results.append({
                "filename": filename,
                "ok": True,
                "doc_id": doc.id,
                "slot_key": doc.slot_key,
                "suggested": slot.slot_key if slot else None,
                "source": source,
            })
        except HTTPException as e:
            results.append({
                "filename": filename, "ok": False, "error": e.detail, "source": source,
            })
        except Exception:
            results.append({
                "filename": filename, "ok": False,
                "error": "Upload fehlgeschlagen", "source": source,
            })

    for f in files:
        fn = f.filename or "upload"
        content = await f.read()
        # ZIP-Archive werden serverseitig entpackt; jedes Member wird wie eine
        # reguläre Datei behandelt (Vendor-Heuristik inklusive).
        if fn.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    members = zf.infolist()
                    if not members:
                        results.append({
                            "filename": fn, "ok": False,
                            "error": "ZIP enthält keine Dateien",
                            "source": "direct",
                        })
                        continue
                    for info in members:
                        member_name = info.filename
                        if _zip_member_is_skippable(member_name):
                            _logger.info(
                                "ZIP-Member übersprungen (hidden/traversal): %r in %r",
                                member_name, fn,
                            )
                            continue
                        if info.file_size > _ZIP_MEMBER_MAX_BYTES:
                            _logger.warning(
                                "ZIP-Member übersprungen (zu groß: %d Bytes): %r in %r",
                                info.file_size, member_name, fn,
                            )
                            results.append({
                                "filename": os.path.basename(member_name) or member_name,
                                "ok": False,
                                "error": "Datei im ZIP zu groß (>50 MB)",
                                "source": f"zip:{fn}",
                            })
                            continue
                        try:
                            member_bytes = zf.read(info)
                        except Exception:
                            _logger.warning(
                                "ZIP-Member nicht lesbar: %r in %r",
                                member_name, fn,
                            )
                            continue
                        # Nur Basename verwenden; Verzeichnispfade im ZIP
                        # interessieren uns nicht (flach behandeln).
                        member_fn = os.path.basename(member_name) or member_name
                        _process_single(
                            filename=member_fn,
                            content_type=_guess_content_type(member_fn),
                            data=member_bytes,
                            source=f"zip:{fn}",
                        )
            except zipfile.BadZipFile:
                results.append({
                    "filename": fn, "ok": False,
                    "error": "ZIP-Datei beschädigt", "source": "direct",
                })
            continue

        _process_single(
            filename=fn,
            content_type=f.content_type or "application/octet-stream",
            data=content,
            source="direct",
        )

    created = sum(1 for r in results if r["ok"])
    return {"created": created, "total": len(results), "results": results}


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


@router.get("/{doc_id}/requirements")
def get_document_requirements(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Anforderungs-Checkliste für dieses Dokument (Self-Check eigener Uploads /
    Audit-Maßstab generierter Vorlagen). Auflösung über slot_key, sonst über
    das (gebundene) Template."""
    from app.services import doc_requirements
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")
    org = get_organization_by_id(db, ctx.org_id)
    pruefteil = org.pruefteil if org else None
    reqs = doc_requirements.requirements_for_slot(doc.slot_key, pruefteil)
    if not reqs:
        reqs = doc_requirements.requirements_for_template(
            doc.generator_template_id or doc.bound_template_id, pruefteil
        )
    return {"doc_id": doc.id, "slot_key": doc.slot_key, "requirements": reqs}


# ─── PREVIEW (Demo-Online-Ansicht) ──────────────────────────────────────────


def _get_generated_tdef_and_context(doc, org):
    """Gemeinsamer Helper für Preview-Endpunkte.

    Gibt (tdef, context) zurück oder wirft 404 wenn nicht generiert / Vorlage fehlt.
    """
    if doc.generator_template_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vorschau ist nur für generierte Dokumente verfügbar.",
        )
    tdef = get_template(doc.generator_template_id)
    if tdef is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vorlage nicht mehr verfügbar.",
        )
    context = _rebuild_context_from_stored(org, tdef, doc.generator_context or {}, doc=doc)
    return tdef, context


@router.get("/{doc_id}/preview")
def get_document_preview_info(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Liefert Metadaten zur Online-Vorschau eines generierten Dokuments.

    Gibt ``{ "page_count": int }`` zurück.
    Nur für generierte Dokumente verfügbar; für alle Tarife nutzbar.
    """
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")

    # Preview rendert via _build_context (braucht Personalstamm) → staff eager laden.
    org = get_organization_with_staff(db, ctx.org_id)
    tdef, context = _get_generated_tdef_and_context(doc, org)

    page_count = render_preview_page_count(tdef, context)
    return {"page_count": page_count}


@router.get("/{doc_id}/preview/{page}")
def get_document_preview_page(
    doc_id: int,
    page: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Liefert eine Seite des generierten Dokuments als PNG-Bild.

    Das Wasserzeichen ist in das Bild eingebrannt (kein markierbarer Text,
    kein direkter PDF-Download möglich).

    - ``page`` ist 0-basiert.
    - Content-Type: image/png
    - Cache-Control: no-store (verhindert Browser-/Proxy-Caching)
    """
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")

    # Preview-Render via _build_context → staff eager laden.
    org = get_organization_with_staff(db, ctx.org_id)
    tdef, context = _get_generated_tdef_and_context(doc, org)

    # Render-Hash über Vorlage + Kontext + Doc-Version/-Status/-updated_at —
    # ändert sich automatisch bei Release, neuer Version oder Re-Render.
    render_hash = preview_cache.compute_render_hash(doc, doc.generator_context)
    cached = preview_cache.get(doc_id, page, render_hash)
    if cached is not None:
        png_bytes = cached
        cache_status = "HIT"
    else:
        png_bytes = render_preview_page_png(tdef, context, page)
        preview_cache.put(doc_id, page, render_hash, png_bytes)
        cache_status = "MISS"

    headers = {
        "Content-Disposition": "inline",
        # Browser/Proxy sollen NICHT cachen (Demo-Watermark, Auth) — der
        # serverseitige LRU reicht und bleibt unter unserer Kontrolle.
        "Cache-Control": "no-store",
        "Content-Length": str(len(png_bytes)),
        "X-Preview-Cache": cache_status,
    }
    return Response(content=png_bytes, media_type="image/png", headers=headers)


@router.get("/{doc_id}/preview-pdf")
def get_document_preview_pdf(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Liefert das vollständige Vorschau-PDF eines generierten Dokuments.

    Lazy-Load-Endpunkt für das Vorschau-Modal (Issue #238):
    - LRU+TTL-Cache (50 PDFs, 5min) gegen redundante WeasyPrint-Läufe.
    - Concurrency-Semaphor (max 3 parallele Renders) gegen Worker-Overload.
    - Demo-Tarif → watermarkiertes PDF mit Kopierschutz (inline).
    - Cache-Control: no-store (kein Browser-/Proxy-Cache, da Auth + Watermark).
    """
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")

    org = get_organization_with_staff(db, ctx.org_id)
    tdef, context = _get_generated_tdef_and_context(doc, org)

    render_hash = preview_cache.compute_render_hash(doc, doc.generator_context)
    cached = pdf_preview_cache.get(doc_id, render_hash)
    if cached is not None:
        pdf_bytes = cached
        cache_status = "HIT"
    else:
        # Concurrency-Limit: max 3 parallele WeasyPrint-Läufe. Synchroner
        # Endpunkt läuft im Threadpool → Thread-Semaphor passt.
        with pdf_preview_cache.acquire_render_slot_sync():
            # Double-Check innerhalb des Slots — falls ein paralleler Aufruf
            # gerade fertig wurde, sparen wir uns den Render.
            cached2 = pdf_preview_cache.get(doc_id, render_hash)
            if cached2 is not None:
                pdf_bytes = cached2
                cache_status = "HIT"
            else:
                is_demo = org_is_demo(org)
                pdf_bytes = render_pdf(tdef, context, watermark=is_demo)
                pdf_preview_cache.put(doc_id, render_hash, pdf_bytes)
                cache_status = "MISS"

    headers = {
        "Content-Disposition": "inline",
        "Cache-Control": "no-store",
        "Content-Length": str(len(pdf_bytes)),
        "X-Preview-Cache": cache_status,
    }
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)


# ─── DOWNLOAD ───────────────────────────────────────────────────────────────


def _get_pdf_bytes_for_doc(doc, org) -> tuple[bytes, bool]:
    """Liefert (pdf_bytes, is_watermarked) für ein Dokument.

    Generierte Dokumente im Demo-Tarif → On-the-fly watermarkiertes PDF.
    Alle anderen → gespeicherte Bytes.
    Gibt (bytes, watermarked) zurück.
    """
    from app.services import document_storage

    is_generated = doc.generator_template_id is not None
    is_demo = org_is_demo(org)

    if is_generated and is_demo:
        tdef = get_template(doc.generator_template_id)
        if tdef is not None:
            ctx = doc.generator_context or {}
            try:
                pdf_bytes = render_pdf(tdef, _rebuild_context_from_stored(org, tdef, ctx, doc=doc), watermark=True)
                return pdf_bytes, True
            except Exception:
                pass  # Fallback auf gespeicherte Datei

    try:
        with document_storage.open_stream(doc.storage_key) as f:
            return f.read(), False
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht mehr im Storage vorhanden",
        ) from exc


def _rebuild_context_from_stored(org, tdef, extra: dict, doc=None, variant=None) -> dict:
    """Baut den Render-Kontext aus Org + gespeichertem extra-Dict neu auf."""
    try:
        return _build_context(org, tdef, extra, doc=doc, variant=variant)
    except Exception:
        return extra


@router.get("/{doc_id}/render")
def render_variant(
    doc_id: int,
    variant: str = Query(default="mappe", description="Ausgabevariante: mappe|aushang|karte|formular"),
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Rendert ein generiertes Dokument in einer Dual-Use-Variante (Aushang/Karte/
    Formular) als PDF. Demo-Tarif → watermarkiert + Kopierschutz (inline);
    bezahlt → sauberes PDF (attachment)."""
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden")
    if doc.generator_template_id is None:
        raise HTTPException(status_code=422, detail="Varianten nur für generierte Dokumente verfügbar")
    tdef = get_template(doc.generator_template_id)
    if tdef is None:
        raise HTTPException(status_code=404, detail="Vorlage nicht mehr verfügbar")
    vdef = tdef.variant(variant)
    if vdef is None:
        allowed = ["mappe"] + [v.key for v in tdef.variants]
        raise HTTPException(status_code=422, detail=f"Ungültige Variante. Erlaubt: {', '.join(allowed)}")

    # Variant-Render via _build_context → staff eager laden.
    org = get_organization_with_staff(db, ctx.org_id)
    is_demo = org_is_demo(org)
    ctx_render = _rebuild_context_from_stored(org, tdef, doc.generator_context or {}, doc=doc, variant=vdef)
    try:
        pdf_bytes = render_pdf(tdef, ctx_render, watermark=is_demo)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Rendering fehlgeschlagen") from exc

    suffix = "" if vdef.key == "mappe" else f"_{vdef.key}"
    base = doc.original_filename.rsplit(".", 1)[0].replace("/", "-")
    fname = f"{base}{suffix}.pdf"
    if is_demo:
        headers = {"Content-Disposition": "inline", "Cache-Control": "no-store"}
    else:
        headers = {"Content-Disposition": _content_disposition(fname)}
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")

    org = get_organization_by_id(db, ctx.org_id)

    is_generated = doc.generator_template_id is not None
    is_demo = org_is_demo(org) if org else False

    if is_generated and is_demo:
        # Demo-Tarif: generierte Dokumente sind nur als Online-Vorschau (Seiten-Bilder)
        # verfügbar — kein direkter PDF-Download (Browser könnte Text extrahieren/speichern).
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Im Demo nur als Online-Vorschau verfügbar — kein Download. "
                "Nach Freischaltung steht der PDF-/Word-Download bereit."
            ),
        )

    from app.services import document_storage

    try:
        stream = document_storage.open_stream(doc.storage_key)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht mehr im Storage vorhanden",
        ) from exc

    headers = {
        "Content-Disposition": _content_disposition(doc.original_filename),
        "Content-Length": str(doc.size_bytes),
    }
    return StreamingResponse(stream, media_type=doc.content_type, headers=headers)


# ─── DOCX EXPORT ────────────────────────────────────────────────────────────


@router.get("/{doc_id}/docx")
def download_docx(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """DOCX-Export für generierte Dokumente.

    Demo-Tarif → 402. Nicht-generierte Dokumente → 400.
    """
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nicht gefunden")

    if doc.generator_template_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="DOCX-Export ist nur für generierte Dokumente verfügbar.",
        )

    # DOCX-Export rendert via _build_context → staff eager laden.
    org = get_organization_with_staff(db, ctx.org_id)
    if org and org_is_demo(org):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Word-Export ist erst nach Freischaltung verfügbar (im Demo gesperrt).",
        )

    tdef = get_template(doc.generator_template_id)
    if tdef is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vorlage nicht mehr verfügbar.",
        )

    try:
        extra = doc.generator_context or {}
        context = _build_context(org, tdef, extra, doc=doc)
        docx_bytes = render_docx(tdef, context)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"DOCX-Generierung fehlgeschlagen: {exc}",
        ) from exc

    docx_filename = doc.original_filename.replace(".pdf", ".docx")
    headers = {
        "Content-Disposition": _content_disposition(docx_filename),
        "Content-Length": str(len(docx_bytes)),
    }
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=headers,
    )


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
    # Inhalts-Freeze: title/doc_type/qb_key/valid_* nur im Status 'entwurf' änderbar.
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden")
    _content_fields = {"title", "doc_type", "qb_key", "valid_from", "valid_until"}
    if doc.status != "entwurf" and (_content_fields & set(fields.keys())):
        raise HTTPException(
            status_code=409,
            detail="Inhalt ist nur im Status 'entwurf' änderbar. Für Änderungen neue Version anlegen.",
        )
    # slot_key / bound_template_id validieren
    if fields.get("slot_key"):
        from app.services import mappe_slots
        if mappe_slots.get_slot(fields["slot_key"]) is None:
            raise HTTPException(status_code=422, detail=f"Unbekannter slot_key: {fields['slot_key']}")
    if fields.get("bound_template_id"):
        from app.services.document_generator import get_template
        if get_template(fields["bound_template_id"]) is None:
            raise HTTPException(status_code=422, detail=f"Unbekannte bound_template_id: {fields['bound_template_id']}")
    return document_service.update_document(
        db,
        org_id=ctx.org_id,
        doc_id=doc_id,
        actor_user_id=ctx.user.id,
        fields=fields,
        ip_address=ip,
        user_agent=ua,
    )


# ─── LEBENSZYKLUS-WORKFLOW (Phase 2) ────────────────────────────────────────


@router.post("/{doc_id}/submit", response_model=DocumentResponse)
def submit_document(
    doc_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    return document_lifecycle.submit(db, org_id=ctx.org_id, doc_id=doc_id, actor=ctx.user)


@router.post("/{doc_id}/release", response_model=DocumentResponse)
def release_document(
    doc_id: int,
    payload: DocumentReleaseRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    return document_lifecycle.release(
        db, org_id=ctx.org_id, doc_id=doc_id, actor=ctx.user,
        valid_from=payload.valid_from, valid_until=payload.valid_until,
        review_date=payload.review_date, change_note=payload.change_note,
    )


@router.post("/{doc_id}/reject", response_model=DocumentResponse)
def reject_document(
    doc_id: int,
    payload: DocumentRejectRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    return document_lifecycle.reject(db, org_id=ctx.org_id, doc_id=doc_id, actor=ctx.user, reason=payload.reason)


@router.post("/{doc_id}/archive", response_model=DocumentResponse)
def archive_document(
    doc_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    return document_lifecycle.archive(db, org_id=ctx.org_id, doc_id=doc_id, actor=ctx.user)


@router.post("/{doc_id}/new-version", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def new_version_document(
    doc_id: int,
    payload: DocumentNewVersionRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    return document_lifecycle.new_version(
        db, org_id=ctx.org_id, doc_id=doc_id, actor=ctx.user, change_note=payload.change_note,
    )


@router.get("/{doc_id}/versions", response_model=list[DocumentResponse])
def list_versions(
    doc_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Vollständige Versionskette eines Dokuments (alle Versionen der Group)."""
    doc = document_repository.get(db, ctx.org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden")
    return document_repository.list_group_versions(db, ctx.org_id, doc.document_group_id)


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
    request: Request,
    background_tasks: BackgroundTasks,
    payload: MappeRequest | None = Body(default=None),
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    # Body ist optional: ohne/leerer Body → ganze Mappe (kein QB-Filter).
    qb_filter = payload.qb_filter if payload else None
    # Mappe rendert im Demo-Fall generierte Dokumente via _build_context
    # (braucht Personalstamm) → staff eager mitladen.
    org = get_organization_with_staff(db, ctx.org_id)
    org_name = org.name if org else ""
    pruefteil = org.pruefteil if org else ""

    # ZIP in tempfile schreiben (nicht als bytes im RAM halten)
    tmp_path = pruefungsmappe_service.build_mappe_zip_to_file(
        db,
        ctx.org_id,
        qb_filter=qb_filter,
        org_name=org_name,
        pruefteil=pruefteil,
        org=org,
    )

    # Tempfile nach dem Senden löschen
    background_tasks.add_task(os.unlink, tmp_path)

    return FileResponse(
        tmp_path,
        media_type="application/zip",
        filename="pruefungsmappe.zip",
    )


@router.post("/mappe.pdf")
@limiter.limit("5/minute")
def generate_mappe_pdf(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: MappeRequest | None = Body(default=None),
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    """Gesamtmappe als ein zusammengefügtes, druckbares PDF (Deckblatt +
    Checkliste + alle PDF-Dokumente)."""
    qb_filter = payload.qb_filter if payload else None
    # Wie /mappe.zip — Demo-Render in der Mappe braucht staff_members.
    org = get_organization_with_staff(db, ctx.org_id)
    org_name = org.name if org else ""
    pruefteil = org.pruefteil if org else ""

    tmp_path = pruefungsmappe_service.build_mappe_pdf_to_file(
        db,
        ctx.org_id,
        qb_filter=qb_filter,
        org_name=org_name,
        pruefteil=pruefteil,
        org=org,
    )

    background_tasks.add_task(os.unlink, tmp_path)

    return FileResponse(
        tmp_path,
        media_type="application/pdf",
        filename="pruefungsmappe.pdf",
    )
