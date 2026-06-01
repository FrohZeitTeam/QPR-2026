"""Dokument-Lebenszyklus / Dokumentenlenkung (Phase 2).

Status-Maschine: entwurf -> in_pruefung -> freigegeben -> abgelaufen | archiviert.
Übergänge laufen über dedizierte Funktionen (NICHT über PATCH). Rollenprüfung,
Audit und Versionsketten (supersede) sind hier gekapselt.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from fastapi import HTTPException, status as http_status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.readiness import ReadinessAnswerEvidence
from app.repositories import document_repository
from app.services import audit_service, document_storage, pdf_preview_cache, preview_cache

logger = logging.getLogger(__name__)

_REVIEW_ROLES = {"inhaber", "qmb"}
_REVIEW_INTERVAL_DAYS = 3 * 365


def _get_or_404(db: Session, org_id: int, doc_id: int) -> Document:
    doc = document_repository.get(db, org_id, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden")
    return doc


def _require_role(actor, *roles: str) -> None:
    if getattr(actor, "role", None) not in roles:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail=f"Diese Aktion erfordert Rolle: {', '.join(roles)}",
        )


def _audit(db, actor, org_id, action, doc, extra=None):
    payload = {"doc_id": doc.id, "version": doc.version, "status": doc.status,
               "group_id": doc.document_group_id}
    if extra:
        payload.update(extra)
    audit_service.log(
        db, user_id=actor.id, org_id=org_id, action=action,
        entity_type="document", entity_id=doc.id, payload=payload,
    )


def _release_failed_audit(db, actor, org_id, doc_id, version, *, reason, detail=None):
    """Audit-Eintrag für gescheiterte Freigabe.

    Wird NACH db.rollback() aufgerufen — die Doc-Mutationen sind weg, daher
    rekonstruieren wir die Payload aus den Parametern statt aus doc (das wäre
    durch rollback expired). Schreibt + committet eigenständig, damit der
    Audit-Eintrag auch bei direkt folgender Exception bestehen bleibt.
    """
    payload = {"doc_id": doc_id, "version": version, "reason": reason}
    if detail is not None:
        # Detail auf vertretbare Länge kappen (Stacktrace-Schutz, keine PII).
        payload["detail"] = detail[:500]
    audit_service.log(
        db, user_id=actor.id, org_id=org_id, action="doc.release_failed",
        entity_type="document", entity_id=doc_id, payload=payload,
    )
    db.commit()


# ── Übergänge ──────────────────────────────────────────────────────────────

def submit(db: Session, *, org_id: int, doc_id: int, actor) -> Document:
    doc = _get_or_404(db, org_id, doc_id)
    if doc.status != "entwurf":
        raise HTTPException(status_code=409, detail=f"Nur aus 'entwurf' möglich (aktuell: {doc.status})")
    doc.status = "in_pruefung"
    db.commit()
    db.refresh(doc)
    _audit(db, actor, org_id, "document.submit", doc, {"from": "entwurf", "to": "in_pruefung"})
    db.commit()
    return doc


def release(db: Session, *, org_id: int, doc_id: int, actor,
            valid_from: date | None = None, valid_until: date | None = None,
            review_date: date | None = None, change_note: str | None = None) -> Document:
    _require_role(actor, *_REVIEW_ROLES)
    doc = _get_or_404(db, org_id, doc_id)
    # Inhaber/QMB dürfen direkt aus 'entwurf' freigeben (Vier-Augen-Schritt
    # 'zur Prüfung einreichen' ist optional, v. a. für kleine Dienste).
    if doc.status not in ("entwurf", "in_pruefung"):
        raise HTTPException(
            status_code=409,
            detail=f"Freigabe nur aus 'entwurf' oder 'in_pruefung' möglich (aktuell: {doc.status})",
        )

    vf = valid_from or date.today()
    rd = review_date or (vf + timedelta(days=_REVIEW_INTERVAL_DAYS))
    if valid_until is not None and valid_until < vf:
        raise HTTPException(status_code=422, detail="valid_until darf nicht vor valid_from liegen")
    if rd < vf:
        raise HTTPException(status_code=422, detail="review_date darf nicht vor valid_from liegen")

    now = datetime.utcnow()
    doc.status = "freigegeben"
    doc.released_by = actor.id
    doc.released_at = now
    if doc.reviewed_at is None:
        doc.reviewed_by = actor.id
        doc.reviewed_at = now
    doc.valid_from = vf
    if valid_until is not None:
        doc.valid_until = valid_until
    doc.review_date = rd
    if change_note:
        doc.change_note = change_note
    # ENTWURF-Präfix aus dem Titel entfernen
    if doc.title.startswith("[ENTWURF] "):
        doc.title = doc.title[len("[ENTWURF] "):]

    # Generierte Dokumente nach Freigabe NEU rendern, damit die Lenkungs-Daten
    # (Gültig ab/bis, geprüft/freigegeben am, Status) in der gespeicherten Datei
    # — und damit in der Prüfungsmappe — erscheinen.
    #
    # WICHTIG (Issue #219): Render-Fehler dürfen NICHT silent geschluckt werden.
    # Sonst wäre der DB-Status 'freigegeben', die gespeicherte Datei aber der
    # alte Entwurf — der MD-Prüfer bekäme formell ein falsches Dokument zu
    # sehen. Wir fangen daher nur spezifische, bekannte Fehler (Engine fehlt,
    # Disk-Full, interne WeasyPrint-Probleme), rollen den ORM-State zurück,
    # protokollieren ein 'doc.release_failed'-Audit und werfen 503.
    if doc.generator_template_id:
        from app.repositories.organization_repository import get_organization_with_staff
        from app.services.document_generator import _build_context, get_template, render_pdf

        tdef = get_template(doc.generator_template_id)
        # Re-Render generierter Dokumente braucht den Personalstamm
        # (Funktionsträger-Ableitung) → explizit mit selectinload laden.
        org = get_organization_with_staff(db, org_id)
        if tdef is not None and org is not None:
            ctx = _build_context(org, tdef, doc.generator_context or {}, doc=doc)
            try:
                pdf = render_pdf(tdef, ctx)
                old_key = doc.storage_key
                new_key, sha, size = document_storage.save(
                    org_id, doc.original_filename or "dokument.pdf", pdf
                )
                doc.storage_key = new_key
                doc.sha256 = sha
                doc.size_bytes = size
                if old_key and old_key != new_key:
                    document_storage.delete(old_key)
            except HTTPException:
                # Render-Engine signalisiert sauber 'nicht verfügbar' (503 etc.) —
                # Status-Mutationen verwerfen, Audit schreiben, re-raise.
                db.rollback()
                logger.warning(
                    "document.release: HTTPException beim Re-Render doc_id=%s version=%s",
                    doc_id, doc.version,
                )
                _release_failed_audit(
                    db, actor, org_id, doc_id, doc.version,
                    reason="render_http_exception",
                )
                raise
            except FileNotFoundError as exc:
                # Storage-Key nicht (mehr) im Filesystem — separater Zweig, weil
                # FileNotFoundError zwar OSError-Subklasse ist, aber semantisch
                # eine andere Ursache hat (Storage-Inkonsistenz statt Disk-Full).
                db.rollback()
                logger.error(
                    "document.release: Datei nicht gefunden doc_id=%s version=%s err=%s",
                    doc_id, doc.version, exc,
                )
                _release_failed_audit(
                    db, actor, org_id, doc_id, doc.version,
                    reason="file_not_found", detail=str(exc),
                )
                raise HTTPException(
                    status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Freigabe fehlgeschlagen: Dokument-Datei nicht auffindbar.",
                ) from exc
            except OSError as exc:
                # Disk-Full beim save(), fehlende System-Libs, etc.
                db.rollback()
                logger.error(
                    "document.release: OSError beim Re-Render/Save doc_id=%s version=%s err=%s",
                    doc_id, doc.version, exc,
                )
                _release_failed_audit(
                    db, actor, org_id, doc_id, doc.version,
                    reason="oserror", detail=str(exc),
                )
                raise HTTPException(
                    status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Freigabe fehlgeschlagen: Dokument konnte nicht neu gerendert/gespeichert werden.",
                ) from exc
            except IntegrityError as exc:
                # DB-Constraint-Verletzung beim Speichern der neuen Storage-Keys
                # (z. B. UNIQUE auf sha256 bei Doppel-Generierung).
                db.rollback()
                logger.warning(
                    "document.release: IntegrityError doc_id=%s version=%s err=%s",
                    doc_id, doc.version, exc,
                )
                _release_failed_audit(
                    db, actor, org_id, doc_id, doc.version,
                    reason="integrity_error", detail=str(exc),
                )
                raise HTTPException(
                    status_code=http_status.HTTP_409_CONFLICT,
                    detail="Freigabe fehlgeschlagen: Datenkonflikt beim Speichern (Constraint-Verletzung).",
                ) from exc
            except Exception as exc:
                # Letzte Schutzlinie für WeasyPrint-Interna (kaputtes HTML, Schrift-
                # problem etc.): die Fehlerhierarchie ist nicht stabil/öffentlich,
                # daher hier ein bewusst breiter Fang — aber MIT vollem Stacktrace-
                # Logging und 500 statt silent swallow. (Issue #219)
                db.rollback()
                logger.exception(
                    "document.release: unerwarteter Render-Fehler doc_id=%s version=%s",
                    doc_id, doc.version,
                )
                _release_failed_audit(
                    db, actor, org_id, doc_id, doc.version,
                    reason="render_error", detail=f"{type(exc).__name__}: {exc}",
                )
                raise HTTPException(
                    status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Freigabe fehlgeschlagen: Unerwarteter Render-Fehler.",
                ) from exc

    # Vorgängerversion archivieren (atomar in derselben Transaktion)
    if doc.supersedes_id is not None:
        parent = document_repository.get(db, org_id, doc.supersedes_id)
        if parent is not None and parent.status in ("freigegeben", "abgelaufen"):
            parent.status = "archiviert"

    db.commit()
    db.refresh(doc)
    # Preview-PNG-Cache leeren: Status/Watermark/Storage haben sich geändert,
    # alte Bytes sind nicht mehr repräsentativ. (Issue #238)
    preview_cache.invalidate(doc.id)
    pdf_preview_cache.invalidate(doc.id)
    _audit(db, actor, org_id, "document.release", doc,
           {"valid_from": vf.isoformat(), "review_date": rd.isoformat()})
    db.commit()
    return doc


def reject(db: Session, *, org_id: int, doc_id: int, actor, reason: str) -> Document:
    _require_role(actor, *_REVIEW_ROLES)
    if not reason or not reason.strip():
        raise HTTPException(status_code=422, detail="Begründung (reason) erforderlich")
    doc = _get_or_404(db, org_id, doc_id)
    if doc.status != "in_pruefung":
        raise HTTPException(status_code=409, detail=f"Nur aus 'in_pruefung' möglich (aktuell: {doc.status})")
    doc.status = "entwurf"
    doc.reviewed_by = None
    doc.reviewed_at = None
    doc.change_note = reason.strip()[:500]
    db.commit()
    db.refresh(doc)
    # reason kann PII enthalten → NICHT ins Audit-Payload
    _audit(db, actor, org_id, "document.reject", doc, {"from": "in_pruefung", "to": "entwurf"})
    db.commit()
    return doc


def archive(db: Session, *, org_id: int, doc_id: int, actor) -> Document:
    _require_role(actor, *_REVIEW_ROLES)
    doc = _get_or_404(db, org_id, doc_id)
    if doc.status not in ("freigegeben", "abgelaufen"):
        raise HTTPException(status_code=409, detail=f"Nur aus 'freigegeben'/'abgelaufen' möglich (aktuell: {doc.status})")
    doc.status = "archiviert"
    db.commit()
    db.refresh(doc)
    _audit(db, actor, org_id, "document.archive", doc)
    db.commit()
    return doc


def new_version(db: Session, *, org_id: int, doc_id: int, actor, change_note: str | None = None) -> Document:
    parent = _get_or_404(db, org_id, doc_id)
    if parent.status not in ("freigegeben", "abgelaufen"):
        raise HTTPException(status_code=409, detail="Neue Version nur aus 'freigegeben'/'abgelaufen' möglich")
    # Nur eine offene Nachfolge-Version je Group
    open_succ = (
        db.query(Document)
        .filter(
            Document.org_id == org_id,
            Document.document_group_id == parent.document_group_id,
            Document.status.in_(("entwurf", "in_pruefung")),
            Document.deleted_at.is_(None),
        )
        .first()
    )
    if open_succ is not None:
        raise HTTPException(status_code=409, detail="Es existiert bereits eine offene Folgeversion")

    # Datei kopieren (neuer Storage-Key), damit Altversion erhalten bleibt
    with document_storage.open_stream(parent.storage_key) as f:
        data = f.read()
    storage_key, sha256, size = document_storage.save(org_id, parent.original_filename, data)

    child = document_repository.create(
        db,
        org_id=org_id,
        qb_key=parent.qb_key,
        doc_type=parent.doc_type,
        title=f"[ENTWURF] {parent.title}" if not parent.title.startswith("[ENTWURF] ") else parent.title,
        original_filename=parent.original_filename,
        storage_key=storage_key,
        content_type=parent.content_type,
        size_bytes=size,
        sha256=sha256,
        valid_from=None,
        valid_until=None,
        uploaded_by_user_id=actor.id,
        generator_template_id=parent.generator_template_id,
        generator_context=parent.generator_context,
        slot_key=parent.slot_key,
        bound_template_id=parent.bound_template_id,
        status="entwurf",
        version=parent.version + 1,
        document_group_id=parent.document_group_id,
        supersedes_id=parent.id,
        change_note=change_note,
        commit=False,
    )
    # Evidence der Altversion auf die neue Version umhängen (UNIQUE beachten)
    evid = (
        db.query(ReadinessAnswerEvidence)
        .filter(ReadinessAnswerEvidence.document_id == parent.id)
        .all()
    )
    for e in evid:
        dup = (
            db.query(ReadinessAnswerEvidence)
            .filter(
                ReadinessAnswerEvidence.answer_id == e.answer_id,
                ReadinessAnswerEvidence.document_id == child.id,
            )
            .first()
        )
        if dup is None:
            e.document_id = child.id
    db.commit()
    db.refresh(child)
    # Preview-Cache des Vorgängers leeren — der MD-Prüfer sieht sonst noch die
    # alten Seiten, obwohl die Versionskette weitergedreht hat. (Issue #238)
    preview_cache.invalidate(parent.id)
    pdf_preview_cache.invalidate(parent.id)
    _audit(db, actor, org_id, "document.new_version", child,
           {"parent_id": parent.id, "new_version": child.version})
    db.commit()
    return child
