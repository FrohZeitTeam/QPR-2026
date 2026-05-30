"""Denormalisierte Org-Readiness-Sicht (Portfolio-Hot-Path, Issue #223 part 2).

1:1 zur Organization. Wird vom Schreibpfad (`upsert_answer`,
`complete_assessment`) inkrementell aktuell gehalten — das Portfolio liest
direkt aus dieser Tabelle, ohne pro Zeile den Katalog-Tree zu materialisieren.

Bewusst NICHT die einzige Wahrheit: jeder Wert ist aus
`build_assessment_detail()` über das neueste Assessment der Org herleitbar
(siehe `recompute_org_summary`). Bei Inkonsistenzen ist der Backfill-Lauf
(`scripts.backfill_readiness_summary`) idempotent und stellt sie wieder her.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class OrgReadinessSummary(Base):
    __tablename__ = "org_readiness_summary"

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    # gruen | gelb | rot | grau — analog readiness_service.compute_scores().
    # NULL nur möglich, wenn die Org noch nie ein Assessment hatte (Edge-Case;
    # i. d. R. wird die Summary erst beim ersten Schreibpfad-Aufruf befüllt).
    overall_ampel: Mapped[str | None] = mapped_column(String(8), nullable=True)

    # Bearbeitungsstand (0..1). Bewusst KEINE Qualitätsnote — siehe Vertrag in
    # readiness_service.compute_scores().
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Anzahl QBs mit Ampel == "rot" (Handlungsbedarf). NOT NULL/Default 0,
    # damit das Portfolio im Edge-Case (leeres Assessment) keinen None liefert.
    bereiche_rot: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    total_items: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_answered: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Zeitpunkt des letzten Recompute (Anzeige im Portfolio + Diagnose).
    last_updated: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
