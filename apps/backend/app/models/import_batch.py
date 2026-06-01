"""ImportBatch + ImportItem — Massenupload + KI-Klassifikation (Issue #252).

Hintergrund
-----------
QMBs schleppen oft hunderte gewachsene Word-/PDF-Dokumente ins QM-System. Sie
manuell den Atlas-Pflichten zuzuordnen ist nicht zumutbar. Der Dokument-First-
Import nimmt einen Massen-Upload (ZIP oder einzelne PDF/DOCX) entgegen, laesst
Claude jede Datei klassifizieren ("welche Atlas-Pflicht passt?") und legt einen
*Vorschlag* pro Dokument an. Der QMB bestaetigt (oder uebersteuert) — erst dann
wird ein echter ``Document``-Datensatz angelegt.

Tabellen
--------
``import_batches``
    Ein Batch pro Upload — Status fuer das Frontend-Polling
    (laufend|fertig|fehler) und Counter (file_count, classified_count,
    confirmed_count) fuer die Progress-Anzeige.

``import_items``
    Ein Eintrag pro entpacktem/uploaded Dokument. Haelt den KI-Vorschlag
    (``vorgeschlagene_pflicht_id``, ``confidence``, ``reasoning``) und den
    Bestaetigungs-Status. Nach Bestaetigung referenziert ``dokument_id`` den
    erzeugten Document-Row.

Tenant-Isolation
----------------
``org_id`` auf ``import_batches`` ist die einzige Tenant-Quelle. ``ImportItem``
erbt die Org-Bindung ueber ``batch_id`` — alle API-Queries joinen daher gegen
``import_batches.org_id == ctx.org_id``.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ImportBatch(Base):
    """Massenupload-Batch — Container fuer N ImportItems."""

    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ``laufend`` solange Klassifikation laeuft; ``fertig`` wenn alle Items
    # einen Vorschlag (oder Reasoning-Fehler) haben; ``fehler`` bei Hard-Fail
    # (Upload nicht entpackbar, KI komplett down, etc.).
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="laufend",
    )

    # Wer hat den Batch hochgeladen? SET NULL bei Userloeschung damit der
    # Audit-Trail erhalten bleibt.
    created_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Anzahl Dateien im Batch (nach Entpacken). Wird beim Upload gesetzt und
    # ist danach unveraenderlich.
    file_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Wie viele Items hat die KI bereits klassifiziert (success oder fail
    # mit reasoning).
    classified_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )

    # Wie viele wurden vom QMB bestaetigt (Document angelegt).
    confirmed_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('laufend','fertig','fehler')",
            name="ck_import_batch_status",
        ),
        Index("ix_import_batches_org_created", "org_id", "created_at"),
    )


class ImportItem(Base):
    """Ein Dokument im Batch mit KI-Vorschlag."""

    __tablename__ = "import_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    batch_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("import_batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    dateiname: Mapped[str] = mapped_column(String(512), nullable=False)

    # Pfad zum tempor. gespeicherten Original-Blob (Storage-Volume). Nach
    # Bestaetigen wird die Datei in den regulaeren Document-Storage uebertragen.
    storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)

    content_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # KI-Vorschlag — nullable, falls Klassifikation fehlschlug.
    vorgeschlagene_pflicht_id: Mapped[str | None] = mapped_column(
        String(120), nullable=True,
    )
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ``vorschlag`` (default), ``bestaetigt`` (Document existiert),
    # ``abgelehnt`` (Item verworfen).
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="vorschlag",
    )

    # FK auf den erzeugten Document-Row nach Bestaetigung (nullable bis dahin).
    dokument_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('vorschlag','bestaetigt','abgelehnt')",
            name="ck_import_item_status",
        ),
        Index("ix_import_items_batch_status", "batch_id", "status"),
    )
