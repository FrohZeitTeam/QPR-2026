"""KI-Action-Suggestions — Cache für KI-generierte Lücken-Maßnahmen (Issue #228).

Hintergrund
-----------
``ki_actions_service.suggest_actions_for_gap`` ruft Anthropic je Lücke auf und
liefert 3 konkrete, umsetzbare Maßnahmen. Damit pro Klick keine KI-Kosten
sprudeln (Wiederholungs-Klicks, mehrere Nutzer:innen pro Org, identische Lücken
über Standorte hinweg), wird das Ergebnis pro „Lücken-Signatur" gecacht.

gap_signature
-------------
Stabiler Hash aus den Dimensionen, die die Maßnahmen tatsächlich bestimmen:
``(item_code, answer_signal, pruefteil)``. Gleiche Signatur in einer anderen Org
desselben Prüfteils → gleiche Maßnahmen, kein neuer KI-Call (DSGVO-unkritisch,
da der Prompt KEINE personenbezogenen Facts der Org verwendet — nur Profil-
Keys gemäß PII-Allowlist analog zum Fachgespräch-Simulator).

TTL
---
7 Tage (siehe ``CACHE_TTL_DAYS`` im Service). Abgelaufene Zeilen werden lazy
beim Lesen ignoriert (kein Cron nötig) — ein periodischer Purge ist trivial
nachrüstbar, falls die Tabelle wächst.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class KiActionSuggestion(Base):
    __tablename__ = "ki_action_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Stabile Lücken-Signatur (sha256-Hex, 64 Zeichen). UNIQUE → eine Zeile je
    # Lücken-Klasse. Bei Cache-Refresh wird die alte Zeile überschrieben.
    gap_signature: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )

    # Komplette KI-Antwort als JSON ({actions: [{title, detail, ...}]}).
    suggestions_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        Index("ix_ki_action_suggestions_created_at", "created_at"),
    )
