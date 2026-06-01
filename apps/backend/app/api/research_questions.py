"""R&D-Research-Page Admin-API — Wissensluecken + Quellen-Uploads.

Endpoints (alle hinter ``require_role("inhaber", "qmb")``):
* ``GET    /api/admin/research/questions``                          — Liste mit Upload-Counts
* ``GET    /api/admin/research/questions/{id}``                     — Detail + Uploads
* ``POST   /api/admin/research/questions/{id}/upload``              — PDF/DOCX (max 50 MB)
* ``GET    /api/admin/research/questions/{id}/uploads/{up}/download`` — Datei-Stream
* ``PUT    /api/admin/research/questions/{id}/status``              — offen|in-research|abgeschlossen
* ``DELETE /api/admin/research/questions/{id}/uploads/{up}``        — Upload entsorgen

CLAUDE.md
---------
Der Admin-Bereich ist aktuell NUR fuer Inhaber/QMB freigegeben. Eine echte
User-Whitelist (``is_admin``-Flag oder Role ``rnd-researcher``) wird in einer
Folge-PR ergaenzt — das Datenmodell traegt bereits ``uploaded_by_user_id``
fuer die spaetere Auditierung pro Researcher.

Tenant-Isolation
----------------
Research-Daten sind ORG-UNABHAENGIG — sie leben in der QPR-2026-DB als
globaler R&D-Pool. Alle Inhaber/QMBs sehen denselben Bestand. Eine
``org_id``-Spalte gibt es bewusst NICHT (Task-Spec). Die Rollen-Schranke
ist deshalb der einzige Schutzmechanismus.

Security
--------
* Magic-Bytes-Cross-Check, MIME-Allowlist, Size-Limit, Slug-Regex.
* Storage-Pfade werden ausschliesslich Server-seitig konstruiert und vor
  jedem Read/Delete gegen das Basisverzeichnis aufgeloest.
"""
from __future__ import annotations

import logging

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role
from app.db.session import get_db
from app.models.research_question import (
    RESEARCH_STATUSES,
    ResearchQuestion,
    ResearchUpload,
)
from app.schemas.research_question import (
    ResearchQuestionDetail,
    ResearchQuestionListItem,
    ResearchStatusUpdate,
    ResearchUploadRead,
    ResearchUploadResponse,
)
from app.services import audit_service, research_question_service as svc

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/admin/research", tags=["research"])


# ── Helpers ─────────────────────────────────────────────────────────────────


def _to_detail(question: ResearchQuestion) -> ResearchQuestionDetail:
    """Mappt das Model auf das Detail-Schema (inkl. Uploads + Pflicht-IDs)."""
    return ResearchQuestionDetail(
        id=question.id,
        titel=question.titel,
        kategorie=question.kategorie,
        frage=question.frage,
        erwartete_quellen=question.erwartete_quellen,
        akzeptanzkriterien=question.akzeptanzkriterien,
        atlas_pflicht_ids=svc.parse_atlas_pflicht_ids(question.atlas_pflicht_ids),
        prioritaet=question.prioritaet,
        status=question.status,
        created_at=question.created_at,
        updated_at=question.updated_at,
        uploads=[ResearchUploadRead.model_validate(u) for u in question.uploads],
    )


def _get_question_or_404(db: Session, question_id: str) -> ResearchQuestion:
    svc.validate_slug(question_id)
    q = db.query(ResearchQuestion).filter(
        ResearchQuestion.id == question_id
    ).one_or_none()
    if q is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research-Frage nicht gefunden",
        )
    return q


# ── Endpoints ───────────────────────────────────────────────────────────────


@router.get(
    "/questions",
    response_model=list[ResearchQuestionListItem],
)
def list_questions(
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Listet alle Research-Fragen mit Upload-Counts.

    Sortierung: Prioritaet (p0->p2) und dann created_at desc — relevante
    Fragen oben.
    """
    rows = (
        db.query(
            ResearchQuestion,
            func.count(ResearchUpload.id).label("upload_count"),
        )
        .outerjoin(ResearchUpload, ResearchUpload.question_id == ResearchQuestion.id)
        .group_by(ResearchQuestion.id)
        .order_by(ResearchQuestion.prioritaet.asc(), ResearchQuestion.created_at.desc())
        .all()
    )
    return [
        ResearchQuestionListItem(
            id=q.id,
            titel=q.titel,
            kategorie=q.kategorie,
            prioritaet=q.prioritaet,
            status=q.status,
            upload_count=int(cnt or 0),
            created_at=q.created_at,
            updated_at=q.updated_at,
        )
        for q, cnt in rows
    ]


@router.get(
    "/questions/{question_id}",
    response_model=ResearchQuestionDetail,
)
def get_question(
    question_id: str,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Detail-Ansicht inkl. komplettem Frage-Text und Uploads."""
    q = _get_question_or_404(db, question_id)
    return _to_detail(q)


@router.post(
    "/questions/{question_id}/upload",
    response_model=ResearchUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_file(
    question_id: str,
    file: UploadFile = File(...),
    notiz: str | None = Body(default=None),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Laedt eine PDF/DOCX hoch (max 50 MB) und legt einen Upload-Eintrag an.

    Validierungen
    -------------
    * Frage existiert (sonst 404).
    * MIME in Allowlist (sonst 415).
    * Dateiendung in Allowlist (sonst 415).
    * Magic-Bytes passen zu MIME+Endung (sonst 415).
    * Dateigroesse <= 50 MB (sonst 413), Datei nicht leer (sonst 400).
    """
    q = _get_question_or_404(db, question_id)

    content_type = (file.content_type or "").lower().strip()
    if content_type not in svc.ALLOWED_MIMES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Nur PDF oder DOCX erlaubt",
        )

    filename = file.filename or "upload"
    suffix = ""
    if "." in filename:
        suffix = "." + filename.rsplit(".", 1)[-1].lower()
    if suffix not in svc.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Dateiendung muss .pdf oder .docx sein",
        )

    # Chunked-Read mit harter Groessengrenze (vermeidet OOM).
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > svc.MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Datei zu gross — max. 50 MB",
            )
        chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Leerer Upload",
        )

    svc.cross_check_signature(declared_mime=content_type, suffix=suffix, raw=data)

    stored_path, size, _sha = svc.store_upload(
        question_id=q.id,
        original_filename=filename,
        data=data,
        suffix=suffix,
    )

    upload = ResearchUpload(
        question_id=q.id,
        filename=filename,
        stored_path=stored_path,
        size_bytes=size,
        content_type=content_type,
        uploaded_by_user_id=ctx.user.id,
        notiz=notiz,
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="research.upload",
        entity_type="research_upload",
        entity_id=upload.id,
        payload={
            "question_id": q.id,
            "size_bytes": size,
            "content_type": content_type,
        },
    )

    return ResearchUploadResponse(
        upload_id=upload.id,
        question_id=q.id,
        filename=filename,
        size_bytes=size,
    )


@router.get(
    "/questions/{question_id}/uploads/{upload_id}/download",
)
def download_upload(
    question_id: str,
    upload_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Streamt eine Upload-Datei als Attachment.

    Wir liefern KEIN inline-Rendering (kein ``Content-Disposition: inline``),
    damit selbst bei einem hypothetischen Magic-Byte-Bypass kein HTML/JS
    direkt im Browser des Researchers ausgefuehrt wird.
    """
    q = _get_question_or_404(db, question_id)
    upload = (
        db.query(ResearchUpload)
        .filter(
            ResearchUpload.id == upload_id,
            ResearchUpload.question_id == q.id,
        )
        .one_or_none()
    )
    if upload is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload nicht gefunden",
        )

    target = svc.resolve_stored_path(upload.stored_path)
    return FileResponse(
        path=str(target),
        media_type=upload.content_type,
        filename=upload.filename,
    )


@router.put(
    "/questions/{question_id}/status",
    response_model=ResearchQuestionDetail,
)
def set_status(
    question_id: str,
    payload: ResearchStatusUpdate = Body(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Setzt den Status (offen/in-research/abgeschlossen)."""
    if payload.status not in RESEARCH_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Ungueltiger Status — erlaubt: "
                + ", ".join(RESEARCH_STATUSES)
            ),
        )
    q = _get_question_or_404(db, question_id)
    old_status = q.status
    q.status = payload.status
    from datetime import datetime as _dt
    q.updated_at = _dt.utcnow()
    db.commit()
    db.refresh(q)

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="research.status_change",
        entity_type="research_question",
        entity_id=None,
        payload={
            "question_id": q.id,
            "from": old_status,
            "to": q.status,
        },
    )
    return _to_detail(q)


@router.delete(
    "/questions/{question_id}/uploads/{upload_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_upload(
    question_id: str,
    upload_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Loescht einen Upload.

    Pragma "nur eigene Uploads loeschen": ein User darf nur entsorgen, was
    er selbst hochgeladen hat — schuetzt vor versehentlichem Loeschen
    fremder Researcher-Materialien. Inhaber/QMB sind hier gleichberechtigt;
    eine spaetere Super-Admin-Rolle koennte das uebersteuern.
    """
    q = _get_question_or_404(db, question_id)
    upload = (
        db.query(ResearchUpload)
        .filter(
            ResearchUpload.id == upload_id,
            ResearchUpload.question_id == q.id,
        )
        .one_or_none()
    )
    if upload is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload nicht gefunden",
        )
    if upload.uploaded_by_user_id is not None and upload.uploaded_by_user_id != ctx.user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nur eigene Uploads koennen geloescht werden",
        )

    stored_path = upload.stored_path
    db.delete(upload)
    db.commit()

    # Storage-Loeschung NACH erfolgreichem Commit — verhindert dass DB und
    # Filesystem auseinanderlaufen, wenn die DB-Transaktion failt.
    svc.delete_stored(stored_path)

    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="research.upload_delete",
        entity_type="research_upload",
        entity_id=upload_id,
        payload={"question_id": q.id},
    )
    return None
