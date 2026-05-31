"""Service-Layer fuer Template-Draft-Versionierung (Issue #266).

Kapselt die Bloat-Schutz-Logik:
  - max. 50 Versionen pro Draft
  - Diff-Schwelle: < 100 Zeichen Unterschied zur letzten Version => Merge

`record_save()` ist der einzige offizielle Weg, eine neue Version
anzulegen — der wird vom Drafts-PUT-Endpoint aufgerufen.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.document_template_draft import DocumentTemplateDraft
from app.models.document_template_version import DocumentTemplateVersion
from app.repositories import document_template_version_repository as repo

# Bloat-Schutz-Parameter — bewusst als Modulkonstanten, damit Tests die
# Schwellen monkey-patchen koennen.
MAX_VERSIONS_PER_DRAFT = 50
MIN_DIFF_CHARS = 100


def _diff_size(a: str, b: str) -> int:
    """Cheap Diff-Mass: |len(a) - len(b)| + Hamming-aehnlicher Mismatch-Count
    auf der gemeinsamen Praefix-Laenge. Reicht voellig, um winzige Edits
    (Tippfehler, Whitespace) von echten Aenderungen zu trennen — ohne ein
    teures Edit-Distance-Calc auf 5 MB Tiptap-HTML.
    """
    if a == b:
        return 0
    len_diff = abs(len(a) - len(b))
    common = min(len(a), len(b))
    # Mismatch-Count auf dem gemeinsamen Praefix.
    mismatches = sum(1 for i in range(common) if a[i] != b[i])
    return len_diff + mismatches


def record_save(
    db: Session,
    *,
    draft: DocumentTemplateDraft,
    content_html: str,
    user_id: int | None,
) -> DocumentTemplateVersion:
    """Legt eine Version fuer den Draft an — mit Bloat-Schutz.

    Regeln:
      1. Identischer Inhalt zur letzten Version  => kein Neueintrag,
         letzte Version wird unveraendert zurueckgegeben.
      2. Diff < MIN_DIFF_CHARS  => letzte Version wird ge-merged (content
         und created_by/at ueberschrieben). Keine neue version_nr.
      3. Sonst neue version_nr = max+1.
      4. Nach Insert: falls > MAX_VERSIONS_PER_DRAFT => aelteste loeschen.

    Achtung: db.commit() liegt beim Caller (analog Drafts-Repository).
    """
    latest = repo.get_latest(db, draft_id=draft.id)

    if latest is not None:
        diff = _diff_size(latest.content_html or "", content_html or "")
        if diff == 0:
            # Exakt gleich — nichts zu tun.
            return latest
        if diff < MIN_DIFF_CHARS:
            # Merge in letzte Version (kein Bloat fuer Tippfehler).
            return repo.overwrite_latest_content(
                db,
                version=latest,
                content_html=content_html,
                created_by=user_id,
            )

    next_nr = (latest.version_nr + 1) if latest is not None else 1
    new_version = repo.create(
        db,
        draft_id=draft.id,
        version_nr=next_nr,
        content_html=content_html,
        created_by=user_id,
    )

    # Bloat-Schutz: max. MAX_VERSIONS_PER_DRAFT behalten.
    repo.delete_oldest(db, draft_id=draft.id, keep=MAX_VERSIONS_PER_DRAFT)
    return new_version


def restore(
    db: Session,
    *,
    draft: DocumentTemplateDraft,
    target_version_nr: int,
    user_id: int | None,
) -> DocumentTemplateVersion:
    """Rollback: alte Version wird als neue Top-Version kopiert.

    Bewusst additiv (kein Loeschen) — der Audit-Trail bleibt erhalten,
    und ein versehentlicher Rollback ist selbst wieder rollback-bar.

    Wird im DocumentTemplateDraft.content_html mit dem alten Inhalt
    ueberschrieben (analog upsert), damit der Editor beim naechsten
    Load die wiederhergestellte Fassung sieht.
    """
    from datetime import datetime

    target = repo.get_version(db, draft_id=draft.id, version_nr=target_version_nr)
    if target is None:
        raise ValueError(f"version_nr {target_version_nr} existiert nicht")

    latest = repo.get_latest(db, draft_id=draft.id)
    next_nr = (latest.version_nr + 1) if latest is not None else 1

    new_version = repo.create(
        db,
        draft_id=draft.id,
        version_nr=next_nr,
        content_html=target.content_html,
        created_by=user_id,
    )

    # Draft selbst auf den restored Inhalt setzen.
    draft.content_html = target.content_html
    draft.updated_by = user_id
    draft.updated_at = datetime.utcnow()

    repo.delete_oldest(db, draft_id=draft.id, keep=MAX_VERSIONS_PER_DRAFT)
    return new_version
