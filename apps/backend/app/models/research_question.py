"""ResearchQuestion + ResearchUpload — R&D-Research-Page Datenmodell.

Eine Research-Frage ist eine Wissensluecke aus dem Atlas-Pivot, die externe
Researcher tief recherchieren. Pro Frage 0..N Uploads (Research-Reports,
Quellen, Expertenstandard-Excerpts).

Status-Lifecycle
----------------
``offen``           — angelegt, noch nicht zugewiesen
``in-research``     — extern in Bearbeitung
``abgeschlossen``   — Ergebnis liegt vor (ggf. Migration nach qm-research-Repo)

Slug-PK
-------
Die ID ist ein Slug (``schmerzassessment-dnqp``). Das ist bewusst gewaehlt,
damit Atlas-Code/Frontend stabil referenzieren koennen, ohne sich an
auto-increment-Integer zu binden.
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


RESEARCH_STATUSES = ("offen", "in-research", "abgeschlossen")
RESEARCH_PRIORITAETEN = ("p0", "p1", "p2")
RESEARCH_KATEGORIEN = (
    "klinisch",
    "regulatorisch",
    "technisch",
    "atlas-coverage",
    "fachlich",
)


class ResearchQuestion(Base):
    __tablename__ = "research_questions"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    titel: Mapped[str] = mapped_column(String(200), nullable=False)
    kategorie: Mapped[str] = mapped_column(String(50), nullable=False)
    frage: Mapped[str] = mapped_column(Text, nullable=False)
    erwartete_quellen: Mapped[str | None] = mapped_column(Text, nullable=True)
    akzeptanzkriterien: Mapped[str | None] = mapped_column(Text, nullable=True)
    # JSON-Array der Atlas-Pflicht-IDs; Strings ohne DB-FK (Atlas ist read-only).
    atlas_pflicht_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    prioritaet: Mapped[str] = mapped_column(
        String(10), nullable=False, default="p2",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="offen",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    uploads = relationship(
        "ResearchUpload",
        back_populates="question",
        cascade="all, delete-orphan",
        lazy="select",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('offen','in-research','abgeschlossen')",
            name="ck_research_questions_status",
        ),
        CheckConstraint(
            "prioritaet IN ('p0','p1','p2')",
            name="ck_research_questions_prioritaet",
        ),
        CheckConstraint(
            "kategorie IN ('klinisch','regulatorisch','technisch','atlas-coverage','fachlich')",
            name="ck_research_questions_kategorie",
        ),
        Index("ix_research_questions_status", "status"),
        Index("ix_research_questions_prioritaet", "prioritaet"),
    )


class ResearchUpload(Base):
    __tablename__ = "research_uploads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[str] = mapped_column(
        String(120),
        ForeignKey("research_questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    # Opaker Storage-Key (research/{q_id}/{ulid}.{ext}) — keine Path-Traversal-Surface.
    stored_path: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    uploaded_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    notiz: Mapped[str | None] = mapped_column(Text, nullable=True)

    question = relationship("ResearchQuestion", back_populates="uploads")

    __table_args__ = (
        Index("ix_research_uploads_question_id", "question_id"),
    )
