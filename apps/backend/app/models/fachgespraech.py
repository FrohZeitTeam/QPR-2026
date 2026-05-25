"""KI-Fachgespräch-Simulator (Projekt P8) — Modelle.

Zwei tenant-scoped Tabellen für das dialogbasierte Prüfungs-Sparring:

  fachgespraech_sessions  — eine Übungs-Session je gewähltem QB + Modus.
  fachgespraech_turns     — die einzelnen Frage/Antwort/Bewertung-Schritte.

Datenschutz (DSGVO Art. 9 / §12 der Spec): In ``fachgespraech_turns`` werden NIE
Klarnamen versorgter Personen gespeichert — die Antwort der Fachkraft ist Freitext
und die UI weist explizit darauf hin, keine identifizierenden Daten einzutippen.
Falls ein P3-Fallbezug aktiv ist, wird ausschließlich eine pseudonyme Fall-ID
verwendet (nie ein Klarname).

Anti-Falsch-grün (§12, höchstes Risiko): ``bewertung`` ist ein reiner ÜBUNGS-Indikator
und wird NIE nach ``readiness_*`` oder ``org_facts`` zurückgeschrieben. Es gibt keinen
Schreibpfad aus diesem Modul in die Readiness-Wahrheit.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

_PRUEFTEILE = "('1a','1b')"
_QB_KEYS = "('QB1','QB2','QB3','QB4','QB5')"
_MODES = "('einfach','standard','streng')"
_STATUS = "('laufend','abgeschlossen','abgebrochen')"
# Übungs-Indikator: A/B/C/D (ABCD-Aspekte), binaer (ja/nein), freitext (kein Score),
# 'offen' = konservative Nicht-Einstufung (Anti-Falsch-grün).
_BEWERTUNG = "('A','B','C','D','binaer_ja','binaer_nein','freitext','offen')"


class FachgespraechSession(Base):
    __tablename__ = "fachgespraech_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Prüfteil zum Zeitpunkt der Session eingefroren (1a/1b).
    pruefteil: Mapped[str] = mapped_column(String(4), nullable=False)
    qb_key: Mapped[str] = mapped_column(String(8), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="standard")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="laufend")

    # Eingefrorener RAG-Kontext (welche facts/Katalog-Items flossen ein →
    # Reproduzierbarkeit + Grounding-Nachweis). Enthält KEINE PII.
    facts_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Gesamt-Auswertung am Ende (Verteilung, Top-Lücken, Empfehlungen).
    summary_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint(
            f"pruefteil IN {_PRUEFTEILE}",
            name="ck_fg_session_pruefteil",
        ),
        CheckConstraint(
            f"qb_key IN {_QB_KEYS}",
            name="ck_fg_session_qb_key",
        ),
        CheckConstraint(
            f"mode IN {_MODES}",
            name="ck_fg_session_mode",
        ),
        CheckConstraint(
            f"status IN {_STATUS}",
            name="ck_fg_session_status",
        ),
        Index("ix_fg_sessions_org_status", "org_id", "status"),
    )


class FachgespraechTurn(Base):
    __tablename__ = "fachgespraech_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("fachgespraech_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)

    # Bezogenes Katalog-Item (Grounding-Anker, muss im geladenen Auszug existieren).
    item_code: Mapped[str | None] = mapped_column(String(24), nullable=True)

    frage: Mapped[str] = mapped_column(Text, nullable=False)
    # Antwort der Fachkraft — null bis beantwortet. KEINE Klarnamen (siehe Modul-Docstring).
    antwort: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Übungs-Indikator (kein freigegebenes Readiness-Signal).
    bewertung: Mapped[str | None] = mapped_column(String(10), nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Strukturiert: {luecken:[], staerken:[], quelle_item_code, disclaimer}.
    feedback_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("session_id", "seq", name="uq_fg_turn_session_seq"),
        CheckConstraint(
            f"bewertung IS NULL OR bewertung IN {_BEWERTUNG}",
            name="ck_fg_turn_bewertung",
        ),
    )
