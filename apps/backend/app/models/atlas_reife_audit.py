"""AtlasReifeAudit — append-only-Eintrag pro Reifegrad-Wechsel.

Jede Aenderung des ``status.atlas_reife``-Feldes einer Pflicht (manuell durch
einen R&D-Reviewer im Admin-UI ODER beim Sync via ``sync_atlas.sh``) erzeugt
hier eine Zeile. Der Audit-Trail ist append-only durch Konvention
(``services.atlas_reife_audit`` ist die einzige Schreibstelle); zusaetzliche
DB-Trigger sind bewusst nicht gesetzt, weil der Schreibpfad ausreichend
schmal ist (anders als ``audit_logs``, wo viele Aufrufer schreiben).

Felder
------
* ``alt_reife = None`` markiert den ersten Eintrag fuer eine Pflicht.
* ``geaendert_durch = None`` markiert eine SYSTEM-Aenderung (Atlas-Sync).
  Hand-geaenderte Eintraege fuehren die User-ID des Reviewers — bei DELETE
  des Users wird die Spalte auf NULL gesetzt, der Audit-Eintrag bleibt
  bestehen (DSGVO-Auskunft + ADR 0005).
* ``atlas_version_sha`` pinnt den Audit-Eintrag an einen qm-research-Snapshot
  und erlaubt es, "wer hat in Welle X welche Pflicht freigegeben" zu
  rekonstruieren.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


REIFE_VALUES = ("entwurf", "review", "freigegeben")


class AtlasReifeAudit(Base):
    __tablename__ = "atlas_reife_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    pflicht_id: Mapped[str] = mapped_column(String(120), nullable=False)

    # alt_reife darf None sein (erster Eintrag fuer eine neue Pflicht).
    alt_reife: Mapped[str | None] = mapped_column(String(20), nullable=True)
    neu_reife: Mapped[str] = mapped_column(String(20), nullable=False)

    # NULL = System-Aenderung (Atlas-Sync). Ondelete SET NULL fuer DSGVO-Loesch.
    geaendert_durch: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    grund: Mapped[str | None] = mapped_column(Text, nullable=True)

    # qm-research-Commit-SHA zum Aenderungszeitpunkt.
    atlas_version_sha: Mapped[str | None] = mapped_column(
        String(64), nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "alt_reife IS NULL OR alt_reife IN ('entwurf','review','freigegeben')",
            name="ck_atlas_reife_audit_alt",
        ),
        CheckConstraint(
            "neu_reife IN ('entwurf','review','freigegeben')",
            name="ck_atlas_reife_audit_neu",
        ),
        # Hot-Path: get_history(pflicht_id) sortiert nach created_at DESC.
        Index(
            "ix_atlas_reife_audit_pflicht_id_created_at",
            "pflicht_id",
            "created_at",
        ),
    )


__all__ = ["AtlasReifeAudit", "REIFE_VALUES"]
