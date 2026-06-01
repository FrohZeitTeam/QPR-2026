"""Versions-History-Endpunkte fuer Document-Template-Drafts (Issue #266).

Routes (prefix /api/cockpit/document-drafts/{draft_id}):
  POST  /versions               -> Save-as-Version (Bloat-geschuetzt)
  GET   /versions               -> Liste {version_nr, created_at, created_by_email}
  GET   /versions/{version_nr}  -> Detail mit content_html
  POST  /restore/{version_nr}   -> Rollback (additiv, neue Top-Version)

Tenant-Isolation: der Draft wird IMMER ueber ctx.org_id geholt (nie aus
dem Body/Pfad). Wer einen draft_id einer fremden Org rein-laedt, kriegt 404.

Integration: das PUT auf /api/cockpit/document-drafts/{template_key}
(siehe document_drafts.py) ruft sinnvollerweise zusaetzlich
``template_version_service.record_save()`` auf, damit Auto-Saves
versioniert werden. Dieser Endpunkt deckt zusaetzlich den Fall ab, dass
das Frontend explizit "Speichern und versionieren" anstoesst.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, require_role, require_usable_org
from app.db.session import get_db
from app.models.user import User
from app.repositories import document_template_version_repository as repo
from app.schemas.document_template_version import (
    TemplateVersionDetail,
    TemplateVersionListItem,
    TemplateVersionRestoreResponse,
)
from app.services import template_version_service
from app.services.html_sanitizer import sanitize_template_html

# Welle-2-Review: Schreibende Operationen (save / restore) gehen NUR an
# Inhaber:innen + QMBs. Reads bleiben fuer jeden ``require_usable_org``-User
# offen — Pflegekraefte sollen die Historie sehen koennen.
_WRITE_ROLES = ("inhaber", "qmb")

_MAX_CONTENT_BYTES = 5 * 1024 * 1024  # 5 MB, analog Drafts


class _SaveVersionRequest(BaseModel):
    content_html: str = Field(default="", max_length=_MAX_CONTENT_BYTES)

router = APIRouter(
    prefix="/api/cockpit/document-drafts/{draft_id}",
    tags=["document-template-versions"],
)


def _resolve_draft(db: Session, ctx: CurrentContext, draft_id: int):
    draft = repo.get_draft_for_org(db, org_id=ctx.org_id, draft_id=draft_id)
    if draft is None:
        # 404 statt 403 — verraet nicht, ob die ID in einer anderen Org existiert.
        raise HTTPException(status_code=404, detail="Draft nicht gefunden")
    return draft


def _user_email(db: Session, user_id: int | None) -> str | None:
    if user_id is None:
        return None
    u = db.get(User, user_id)
    return u.email if u is not None else None


@router.post(
    "/versions",
    response_model=TemplateVersionListItem,
    status_code=status.HTTP_201_CREATED,
)
def save_version(
    draft_id: int,
    payload: _SaveVersionRequest,
    ctx: CurrentContext = Depends(require_role(*_WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    """Speichert den aktuellen Inhalt als (potentiell neue) Version.

    Bloat-Schutz greift im Service:
      - identisch zur letzten Version => no-op
      - SequenceMatcher-Ratio >= 0.98 => Merge in letzte Version
      - sonst                          => neue version_nr, alte > 50 fliegen raus

    Welle-2-Review: nur Inhaber:innen + QMBs duerfen Versionen schreiben.
    ``content_html`` wird vorab gegen die Tiptap-Allowlist sanitisiert
    (gleich wie Drafts-PUT).
    """
    draft = _resolve_draft(db, ctx, draft_id)
    safe_html = sanitize_template_html(payload.content_html)
    version = template_version_service.record_save(
        db,
        draft=draft,
        content_html=safe_html,
        user_id=ctx.user.id,
    )
    db.commit()
    db.refresh(version)
    return TemplateVersionListItem(
        version_nr=version.version_nr,
        created_at=version.created_at,
        created_by_email=_user_email(db, version.created_by),
    )


@router.get("/versions", response_model=list[TemplateVersionListItem])
def list_versions(
    draft_id: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    draft = _resolve_draft(db, ctx, draft_id)
    versions = repo.list_versions(db, draft_id=draft.id)
    return [
        TemplateVersionListItem(
            version_nr=v.version_nr,
            created_at=v.created_at,
            created_by_email=_user_email(db, v.created_by),
        )
        for v in versions
    ]


@router.get("/versions/{version_nr}", response_model=TemplateVersionDetail)
def get_version(
    draft_id: int,
    version_nr: int,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    draft = _resolve_draft(db, ctx, draft_id)
    version = repo.get_version(db, draft_id=draft.id, version_nr=version_nr)
    if version is None:
        raise HTTPException(status_code=404, detail="Version nicht gefunden")
    return TemplateVersionDetail(
        version_nr=version.version_nr,
        created_at=version.created_at,
        content_html=version.content_html,
        created_by_email=_user_email(db, version.created_by),
    )


@router.post(
    "/restore/{version_nr}",
    response_model=TemplateVersionRestoreResponse,
    status_code=status.HTTP_200_OK,
)
def restore_version(
    draft_id: int,
    version_nr: int,
    ctx: CurrentContext = Depends(require_role(*_WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    """Rollback einer alten Version (additiv).

    Welle-2-Review: nur Inhaber:innen + QMBs — sonst koennte eine Pflegekraft
    versehentlich (oder boeswillig) den aktuellen Stand auf eine alte Fassung
    zuruecksetzen.
    """
    draft = _resolve_draft(db, ctx, draft_id)
    target = repo.get_version(db, draft_id=draft.id, version_nr=version_nr)
    if target is None:
        raise HTTPException(status_code=404, detail="Version nicht gefunden")
    try:
        new_version = template_version_service.restore(
            db,
            draft=draft,
            target_version_nr=version_nr,
            user_id=ctx.user.id,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    db.commit()
    db.refresh(new_version)
    return TemplateVersionRestoreResponse(
        restored_from_version_nr=version_nr,
        new_version_nr=new_version.version_nr,
        content_html=new_version.content_html,
    )
