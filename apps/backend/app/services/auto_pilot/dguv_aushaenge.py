"""Auto-Pilot: DGUV-Pflicht-Aushaenge jaehrlich erzeugen (Issue #273).

Filterung
---------
Aus dem Compliance-Atlas werden alle Pflichten geladen, die:
  - ``pflicht.art == "aushang"`` haben
  - aus einer DGUV-Quelle stammen (``quelle.gesetz`` beginnt mit "DGUV")

Pro Treffer wird ein Aushang-PDF erzeugt und als ``generated_documents``-
Eintrag (Tabelle ``documents``) abgelegt. Anschliessend bekommt jede QMB der
Org eine Mail mit der Liste der frisch generierten Aushaenge.

Robustheit
----------
Der Job darf nicht den taeglichen Scheduler-Lauf killen, wenn eine einzelne
Pflicht keinen Aushang-Renderer hat. Wir bauen daher pro Pflicht ein
minimales, generisches Aushang-PDF on-the-fly (Reportlab) statt uns auf eine
fertige Jinja-Vorlage zu verlassen. Das hat den positiven Nebeneffekt, dass
neue DGUV-Pflichten im Atlas sofort vom Auto-Pilot abgedeckt sind, ohne dass
fuer jede einzeln eine ``.html.j2`` ergaenzt werden muss.

Tenant-Isolation: ``org_id`` ist in jedem Repository-Call der erste Filter.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.atlas.models import Pflicht
from app.core.settings import settings
from app.models.auto_pilot_job import AutoPilotJob
from app.models.document import Document
from app.models.user import User
from app.repositories import document_repository
from app.services import audit_service, document_storage
from app.services.email_service import _WRAP, send_email

logger = logging.getLogger("app.auto_pilot.dguv_aushaenge")

JOB_TYP = "dguv-aushaenge"


@dataclass
class DguvRunResult:
    """Ergebnis eines DGUV-Aushaenge-Laufs fuer eine Org."""

    org_id: int
    generated_documents: list[int]
    skipped: list[str]
    qmb_recipients: list[str]
    email_sent: bool
    deduped: list[str]

    @property
    def count(self) -> int:
        return len(self.generated_documents)


# ─── Atlas-Filter ────────────────────────────────────────────────────────────


def select_dguv_aushaenge(atlas_repo) -> list[Pflicht]:
    """Liefert alle Atlas-Pflichten mit art=aushang AND quelle.gesetz LIKE 'DGUV%'.

    Atlas-Repo kann ``None`` sein (App boot ohne Atlas) — dann leere Liste.
    """
    if atlas_repo is None:
        return []
    out: list[Pflicht] = []
    for p in atlas_repo.master_pflichten:
        art_value = getattr(p.pflicht.art, "value", str(p.pflicht.art))
        if art_value != "aushang":
            continue
        gesetz = (p.quelle.gesetz or "").strip()
        if not gesetz.upper().startswith("DGUV"):
            continue
        out.append(p)
    return out


# ─── PDF-Renderer (minimaler, robuster Aushang) ──────────────────────────────


def _render_aushang_pdf(pflicht: Pflicht, org_name: str) -> bytes:
    """Erzeugt ein einfaches A4-PDF mit dem Aushang-Inhalt.

    Bewusst NICHT WeasyPrint, weil das in der Test-/CI-Umgebung Systembibliotheken
    voraussetzt (pango/gobject). Wir nutzen reportlab, das pure-Python ist.
    """
    # Lazy import — reportlab steckt schon als transitive Dependency drin
    # (intake_pdf nutzt sie); kein extra requirements-Update noetig.
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=20 * mm, bottomMargin=20 * mm,
        title=pflicht.titel,
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle(
        "AushangH1", parent=styles["Heading1"], fontSize=22, leading=26,
        spaceAfter=10 * mm,
    )
    body = ParagraphStyle(
        "AushangBody", parent=styles["BodyText"], fontSize=12, leading=16,
    )
    small = ParagraphStyle(
        "AushangSmall", parent=styles["BodyText"], fontSize=9, leading=12,
        textColor="#666666",
    )

    flow = [
        Paragraph(f"Pflicht-Aushang: {pflicht.titel}", h1),
        Paragraph(f"<b>Einrichtung:</b> {org_name}", body),
        Spacer(1, 4 * mm),
        Paragraph(
            f"<b>Rechtsgrundlage:</b> {pflicht.quelle.gesetz}"
            + (f" {pflicht.quelle.paragraph}" if pflicht.quelle.paragraph else ""),
            body,
        ),
        Spacer(1, 4 * mm),
        Paragraph(pflicht.pflicht.beschreibung, body),
        Spacer(1, 6 * mm),
        Paragraph(
            f"Auto-Pilot generiert am {date.today().isoformat()} — naechste "
            "Aktualisierung in 12 Monaten.",
            small,
        ),
    ]
    doc.build(flow)
    return buf.getvalue()


# ─── QMB-Empfaenger ──────────────────────────────────────────────────────────


def _qmb_recipients(db: Session, org_id: int) -> list[str]:
    """E-Mail-Adressen der aktiven QMBs (und Inhaber-Fallback) der Org.

    Falls keine QMB hinterlegt ist, schicken wir an den Inhaber — sonst wuerde
    die Benachrichtigung still im Off versickern.
    """
    qmbs = (
        db.query(User)
        .filter(
            User.org_id == org_id,
            User.role == "qmb",
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .all()
    )
    if qmbs:
        return [u.email for u in qmbs if u.email]
    # Fallback: Inhaber
    inhaber = (
        db.query(User)
        .filter(
            User.org_id == org_id,
            User.role == "inhaber",
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .all()
    )
    return [u.email for u in inhaber if u.email]


def _send_qmb_email(*, to: list[str], org_name: str, docs: list[Document]) -> bool:
    if not to or not docs:
        return False
    rows = "".join(
        f"<li style='margin:4px 0'>"
        f"<strong>{d.title}</strong> "
        f"<span style='color:#666;font-size:12px'>"
        f"(Rechtsgrundlage: {(d.generator_context or {}).get('gesetz','—')})"
        f"</span>"
        f"</li>"
        for d in docs
    )
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""
    docs_link = f"{base}/dokumente" if base else ""
    body = (
        f"<p>Hallo,</p>"
        f"<p>der Auto-Pilot hat fuer <strong>{org_name}</strong> die "
        f"DGUV-Pflicht-Aushaenge frisch generiert "
        f"(<strong>{len(docs)}</strong>):</p>"
        f"<ul>{rows}</ul>"
        f"<p style='font-size:12px;color:#555;margin-top:14px'>"
        f"Bitte sichten und im Betrieb aushaengen bzw. im Intranet verteilen. "
        f"Naechste automatische Aktualisierung in 12 Monaten."
        f"</p>"
    )
    if docs_link:
        body += (
            f"<p style='margin:16px 0'>"
            f"<a href='{docs_link}' style='display:inline-block;background:#2e86c1;"
            f"color:#fff;text-decoration:none;padding:10px 18px;border-radius:6px;"
            f"font-weight:600'>Dokumente oeffnen</a>"
            f"</p>"
        )
    return send_email(
        to=", ".join(to),
        subject=f"QPR-2026 — DGUV-Aushaenge automatisch generiert ({org_name})",
        html=_WRAP.format(body=body),
    )


# ─── Haupt-Eintrittspunkt ─────────────────────────────────────────────────────


def run_for_org(
    db: Session,
    *,
    org_id: int,
    atlas_repo=None,
    actor_user_id: int | None = None,
) -> DguvRunResult:
    """Generiert alle DGUV-Aushaenge fuer eine Org und informiert die QMB.

    Args:
        db: aktive DB-Session.
        org_id: Ziel-Org (Tenant-Scope).
        atlas_repo: optional — der Aufrufer hat das ``app.state.atlas_repo``
            in der Hand. Wenn ``None``, versuchen wir spaet zu laden.
        actor_user_id: User-ID des Triggers (Audit/Document-Owner). ``None``
            heisst „Scheduler" — der Document-Owner bleibt dann None.

    Returns:
        DguvRunResult mit den generierten Document-IDs.
    """
    from app.repositories.organization_repository import get_organization_by_id

    org = get_organization_by_id(db, org_id)
    if org is None:
        raise ValueError(f"Organisation {org_id} existiert nicht")

    # Atlas lazy laden, falls Aufrufer keinen Repo uebergibt
    if atlas_repo is None:
        try:
            from app.atlas import load_atlas
            atlas_repo = load_atlas(strict=False)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "auto_pilot_atlas_unavailable",
                extra={"org_id": org_id, "error": str(exc)},
            )
            atlas_repo = None

    pflichten = select_dguv_aushaenge(atlas_repo)
    logger.info(
        "auto_pilot_dguv_run_start",
        extra={"org_id": org_id, "pflichten_count": len(pflichten)},
    )

    # Idempotenz: Pro (org_id, generator_template_id, today) wird hoechstens
    # ein Document erzeugt. Verhindert, dass Mehrfach-Klick auf
    # POST /run-now Dokumentenliste + Mail-Inbox zumuellt.
    today = date.today()
    existing_today_keys = {
        row[0]
        for row in db.query(Document.generator_template_id)
        .filter(
            Document.org_id == org_id,
            Document.generator_template_id.like("auto_pilot_dguv:%"),
            Document.created_at >= today,
        )
        .all()
        if row[0]
    }

    generated_docs: list[Document] = []
    skipped: list[str] = []
    deduped: list[str] = []

    for pflicht in pflichten:
        generator_key = f"auto_pilot_dguv:{pflicht.id}"
        if generator_key in existing_today_keys:
            deduped.append(pflicht.id)
            continue
        try:
            pdf_bytes = _render_aushang_pdf(pflicht, org.name)
            safe_title = pflicht.titel.replace("/", "-").replace("\\", "-")
            safe_title = safe_title.replace(" ", "_")[:80]
            filename = f"Aushang_{safe_title}.pdf"
            storage_key, sha256, size = document_storage.save(
                org_id, filename, pdf_bytes,
            )
            doc = document_repository.create(
                db,
                org_id=org_id,
                qb_key=None,
                doc_type="sonstiges",
                title=f"[AUTO-PILOT] {pflicht.titel}",
                original_filename=filename,
                storage_key=storage_key,
                content_type="application/pdf",
                size_bytes=size,
                sha256=sha256,
                valid_from=date.today(),
                valid_until=None,
                uploaded_by_user_id=actor_user_id,
                generator_template_id=generator_key,
                generator_context={
                    "pflicht_id": pflicht.id,
                    "gesetz": pflicht.quelle.gesetz,
                    "paragraph": pflicht.quelle.paragraph,
                    "auto_pilot_job": JOB_TYP,
                },
                status="entwurf",
                commit=False,
            )
            generated_docs.append(doc)
        except Exception as exc:  # noqa: BLE001 — ein kaputter Aushang killt nicht den Lauf
            logger.exception(
                "auto_pilot_dguv_render_failed",
                extra={"org_id": org_id, "pflicht_id": pflicht.id, "error": str(exc)},
            )
            skipped.append(pflicht.id)

    if generated_docs:
        db.commit()
        for d in generated_docs:
            db.refresh(d)

    recipients = _qmb_recipients(db, org_id)
    email_sent = _send_qmb_email(
        to=recipients, org_name=org.name, docs=generated_docs,
    )

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="auto_pilot.dguv_aushaenge_run",
        entity_type="auto_pilot_job",
        entity_id=None,
        payload={
            "generated_count": len(generated_docs),
            "skipped": skipped,
            "deduped": deduped,
            "recipients_count": len(recipients),
            "email_sent": email_sent,
        },
    )

    # Job-Status aktualisieren — nur weiterschieben, wenn der Lauf
    # tatsaechlich (mind. eine) Pflicht behandelt hat.
    #
    # Robustheit: scheitern ALLE PDF-Renders, wird die Periode nicht still
    # weitergeschoben — sonst waere der naechste Versuch erst in 12 Monaten.
    # Akzeptanz-Bedingung: entweder mindestens ein Dokument erzeugt, oder
    # alles bereits heute idempotent abgedeckt (deduped == alle Pflichten,
    # also re-runs am selben Tag).
    job = (
        db.query(AutoPilotJob)
        .filter(
            AutoPilotJob.org_id == org_id,
            AutoPilotJob.job_typ == JOB_TYP,
        )
        .one_or_none()
    )
    period_advanced = False
    if job is not None:
        all_handled_via_idempotency = (
            bool(pflichten)
            and len(deduped) == len(pflichten)
            and not skipped
        )
        if generated_docs or all_handled_via_idempotency:
            job.letzte_ausfuehrung = today
            # +12 Monate (Schaltjahr-tolerant)
            try:
                job.naechste_ausfuehrung = today.replace(year=today.year + 1)
            except ValueError:
                # 29.02. → 28.02. im Folgejahr
                job.naechste_ausfuehrung = today.replace(
                    year=today.year + 1, day=28,
                )
            period_advanced = True
        else:
            logger.warning(
                "auto_pilot_dguv_period_not_advanced",
                extra={
                    "org_id": org_id,
                    "pflichten_count": len(pflichten),
                    "skipped_count": len(skipped),
                    "deduped_count": len(deduped),
                    "reason": "alle_pflichten_gescheitert_oder_leer",
                },
            )
        db.commit()

    logger.info(
        "auto_pilot_dguv_run_done",
        extra={
            "org_id": org_id,
            "generated_count": len(generated_docs),
            "skipped_count": len(skipped),
            "deduped_count": len(deduped),
            "email_sent": email_sent,
            "period_advanced": period_advanced,
        },
    )

    return DguvRunResult(
        org_id=org_id,
        generated_documents=[d.id for d in generated_docs],
        skipped=skipped,
        qmb_recipients=recipients,
        email_sent=email_sent,
        deduped=deduped,
    )
