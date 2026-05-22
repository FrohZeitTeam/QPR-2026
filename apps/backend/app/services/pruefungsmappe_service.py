"""Prüfungsmappe-Service.

Erzeugt ein ZIP-Archiv mit:
  - 00_Deckblatt_Inhaltsverzeichnis.pdf  (ReportLab)
  - QB1_…/ … QB5_…/ Ordner mit den hochgeladenen Dateien
  - 00_Ohne_Zuordnung/ für Dokumente ohne QB-Schlüssel
"""

from __future__ import annotations

import io
import os
import tempfile
import zipfile
from datetime import date, datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories import document_repository
from app.services import document_storage
from app.services.document_generator import _build_context, get_template, org_is_demo, render_pdf

# Mapping QB-Key → langer Ordnername (QPR-Konvention)
_QB_FOLDER: dict[str, str] = {
    "QB1": "QB1_Allgemeine_und_risikobezogene_Aspekte",
    "QB2": "QB2_Individuell_vereinbarte_Leistungen",
    "QB3": "QB3_Aerztlich_verordnete_Massnahmen",
    "QB4": "QB4_Weitere_personenbezogene_Aspekte",
    "QB5": "QB5_Organisatorische_Aspekte",
}
_NO_QB_FOLDER = "00_Ohne_Zuordnung"

PAGE_W, PAGE_H = A4
MARGIN_LEFT = 2.5 * cm
MARGIN_RIGHT = 2.5 * cm
CONTENT_WIDTH = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT


def _word_wrap(text: str, max_chars: int = 90) -> list[str]:
    """Einfacher Word-Wrap: liefert Liste von Zeilen."""
    words = text.split()
    lines: list[str] = []
    line: list[str] = []
    for w in words:
        if sum(len(x) for x in line) + len(line) + len(w) > max_chars:
            lines.append(" ".join(line))
            line = [w]
        else:
            line.append(w)
    if line:
        lines.append(" ".join(line))
    return lines or [""]


def _fmt_date(d: date | None) -> str:
    if d is None:
        return "–"
    return d.strftime("%d.%m.%Y")


def _expiry_warning(valid_until: date | None) -> str:
    if valid_until is None:
        return ""
    today = date.today()
    delta = (valid_until - today).days
    if delta < 0:
        return "  [ABGELAUFEN]"
    if delta <= 90:
        return f"  [läuft ab in {delta} Tagen]"
    return ""


def _build_cover_pdf(
    org_name: str,
    pruefteil: str,
    docs: list[Document],
    qb_filter: list[str] | None,
) -> bytes:
    """Erzeugt Deckblatt + Inhaltsverzeichnis als PDF-Bytes."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    # ── Titelbereich ────────────────────────────────────────────────────
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(colors.HexColor("#1A3A5C"))
    c.drawString(MARGIN_LEFT, PAGE_H - 2.5 * cm, "QPR-2026")

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, PAGE_H - 3.5 * cm, "Prüfungsmappe")

    c.setFont("Helvetica", 11)
    c.drawString(MARGIN_LEFT, PAGE_H - 4.2 * cm, f"Einrichtung: {org_name}")
    c.drawString(MARGIN_LEFT, PAGE_H - 4.8 * cm, f"Prüfteil: {pruefteil}")
    c.drawString(
        MARGIN_LEFT,
        PAGE_H - 5.4 * cm,
        f"Erstellt am: {datetime.utcnow().strftime('%d.%m.%Y %H:%M')} UTC",
    )
    if qb_filter:
        c.drawString(
            MARGIN_LEFT,
            PAGE_H - 6.0 * cm,
            f"Filter QB: {', '.join(sorted(qb_filter))}",
        )

    # Trennlinie
    y = PAGE_H - 6.8 * cm
    c.setStrokeColor(colors.HexColor("#1A3A5C"))
    c.setLineWidth(1.5)
    c.line(MARGIN_LEFT, y, PAGE_W - MARGIN_RIGHT, y)

    # ── Inhaltsverzeichnis ───────────────────────────────────────────────
    y -= 0.6 * cm
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_LEFT, y, "Inhaltsverzeichnis")
    y -= 0.8 * cm

    # Gruppiere nach QB (dann keine-QB)
    groups: dict[str | None, list[Document]] = {}
    for doc in docs:
        groups.setdefault(doc.qb_key, []).append(doc)

    # Reihenfolge: QB1..QB5, dann None
    ordered_keys: list[str | None] = [k for k in ["QB1", "QB2", "QB3", "QB4", "QB5"] if k in groups]
    if None in groups:
        ordered_keys.append(None)

    for qb in ordered_keys:
        if y < 3.0 * cm:
            # Neue Seite falls nötig
            _draw_footer(c)
            c.showPage()
            y = PAGE_H - 2.5 * cm

        folder = _QB_FOLDER.get(qb, _NO_QB_FOLDER) if qb else _NO_QB_FOLDER
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.HexColor("#1A3A5C"))
        c.drawString(MARGIN_LEFT, y, folder.replace("_", " "))
        y -= 0.5 * cm

        for doc in groups[qb]:
            if y < 3.0 * cm:
                _draw_footer(c)
                c.showPage()
                y = PAGE_H - 2.5 * cm

            warning = _expiry_warning(doc.valid_until)
            line_text = (
                f"  • [{doc.doc_type}] {doc.title} "
                f"(gültig: {_fmt_date(doc.valid_from)} – {_fmt_date(doc.valid_until)})"
                f"{warning}"
            )
            # Word-Wrap
            wrapped = _word_wrap(line_text, max_chars=85)
            c.setFont("Helvetica", 9)
            c.setFillColor(colors.black)
            for line in wrapped:
                if warning and line == wrapped[-1]:
                    c.setFillColor(colors.HexColor("#CC3300"))
                c.drawString(MARGIN_LEFT, y, line)
                c.setFillColor(colors.black)
                y -= 0.4 * cm

        y -= 0.3 * cm

    if y < 4.0 * cm:
        _draw_footer(c)
        c.showPage()

    _draw_footer(c)
    c.save()
    return buf.getvalue()


def _draw_footer(c: canvas.Canvas) -> None:
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.grey)
    c.drawString(MARGIN_LEFT, 1.5 * cm, "Generiert von QPR-2026 — vertraulich")
    c.drawRightString(
        PAGE_W - MARGIN_RIGHT,
        1.5 * cm,
        f"Datum: {date.today().strftime('%d.%m.%Y')}",
    )


def _collect_docs(
    db: Session,
    org_id: int,
    qb_filter: list[str] | None,
) -> list[Document]:
    """Lädt die relevanten Dokumente für die Mappe."""
    if qb_filter:
        docs: list[Document] = []
        for qb in qb_filter:
            docs.extend(document_repository.list_docs(db, org_id, qb_key=qb))
        # Dokumente ohne QB-Key immer einbeziehen (00_Ohne_Zuordnung)
        docs.extend(document_repository.list_docs(db, org_id, qb_key=None))
        return docs
    # Kein Filter → alle Dokumente (Sentinel = nicht übergeben)
    return document_repository.list_docs(db, org_id)


def _get_doc_bytes_for_mappe(doc: Document, org) -> bytes:
    """Liefert die Bytes für ein Dokument in der Mappe.

    Generierte Dokumente im Demo-Tarif → watermarkiertes PDF on-the-fly.
    Bezahlte/nicht-generierte Dokumente → gespeicherte Bytes.
    """
    is_generated = doc.generator_template_id is not None
    is_demo = org_is_demo(org) if org is not None else False

    if is_generated and is_demo:
        tdef = get_template(doc.generator_template_id)
        if tdef is not None:
            try:
                extra = doc.generator_context or {}
                context = _build_context(org, tdef, extra)
                return render_pdf(tdef, context, watermark=True)
            except Exception:
                pass  # Fallback auf gespeicherte Bytes

    with document_storage.open_stream(doc.storage_key) as f:
        return f.read()


def build_mappe_zip_to_file(
    db: Session,
    org_id: int,
    *,
    qb_filter: list[str] | None = None,
    org_name: str = "",
    pruefteil: str = "",
    org=None,
) -> str:
    """Erzeugt die vollständige Prüfungsmappe als temporäre ZIP-Datei.

    Schreibt das ZIP direkt auf Disk (nicht als bytes im RAM).
    Der Aufrufer ist für das Löschen der Datei verantwortlich.

    org: Org-Objekt für Demo-Wasserzeichen-Logik (optional).

    Returns:
        Absoluter Pfad zur temporären ZIP-Datei.
    """
    docs = _collect_docs(db, org_id, qb_filter)
    cover_pdf = _build_cover_pdf(org_name, pruefteil, docs, qb_filter)

    # Temporäre Datei anlegen (delete=False — Aufrufer löscht nach dem Senden)
    tmp = tempfile.NamedTemporaryFile(
        suffix=".zip", prefix="pruefungsmappe_", delete=False
    )
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("00_Deckblatt_Inhaltsverzeichnis.pdf", cover_pdf)

            for doc in docs:
                folder = _QB_FOLDER.get(doc.qb_key, _NO_QB_FOLDER) if doc.qb_key else _NO_QB_FOLDER
                safe_name = f"{doc.id:06d}_{doc.original_filename}"
                zip_path = f"{folder}/{safe_name}"

                try:
                    doc_bytes = _get_doc_bytes_for_mappe(doc, org)
                    zf.writestr(zip_path, doc_bytes)
                except FileNotFoundError:
                    zf.writestr(
                        zip_path + ".missing.txt",
                        f"Datei nicht gefunden: {doc.storage_key}\n",
                    )
    except Exception:
        # Bei Fehler: tempfile aufräumen
        tmp.close()
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
        raise

    tmp.close()
    return tmp.name


def build_mappe_zip(
    db: Session,
    org_id: int,
    *,
    qb_filter: list[str] | None = None,
    org_name: str = "",
    pruefteil: str = "",
    org=None,
) -> bytes:
    """Erzeugt die vollständige Prüfungsmappe als ZIP-Bytes (Legacy-API).

    Wird intern von Tests genutzt. Für die API bitte build_mappe_zip_to_file
    verwenden.

    org: Org-Objekt für Demo-Wasserzeichen-Logik (optional).
    """
    docs = _collect_docs(db, org_id, qb_filter)
    cover_pdf = _build_cover_pdf(org_name, pruefteil, docs, qb_filter)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("00_Deckblatt_Inhaltsverzeichnis.pdf", cover_pdf)

        for doc in docs:
            folder = _QB_FOLDER.get(doc.qb_key, _NO_QB_FOLDER) if doc.qb_key else _NO_QB_FOLDER
            safe_name = f"{doc.id:06d}_{doc.original_filename}"
            zip_path = f"{folder}/{safe_name}"

            try:
                doc_bytes = _get_doc_bytes_for_mappe(doc, org)
                zf.writestr(zip_path, doc_bytes)
            except FileNotFoundError:
                zf.writestr(
                    zip_path + ".missing.txt",
                    f"Datei nicht gefunden: {doc.storage_key}\n",
                )

    return buf.getvalue()
