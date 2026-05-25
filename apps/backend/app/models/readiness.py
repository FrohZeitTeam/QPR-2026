"""Readiness-Assessment-Modelle — tenant-scoped.

readiness_assessments:      QPR-Readiness-Check je Org + Katalogversion.
readiness_answers:          Antworten je Prüfpunkt (item) in einem Assessment.
readiness_answer_evidence:  Verknüpfte Dokumente zu einer Antwort.
"""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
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

_ASSESSMENT_STATUS = "('in_progress','completed','archived')"
# Feinschliff: additive Erweiterung um QPR-Bewertungswerte. Altwerte
# (erfuellt/teilweise/nicht_zutreffend) bleiben für Alt-Assessments gültig.
#   A/B/C/D + entfaellt → personenbezogene Aspekte (QB1-3/1a, QB1/1b)
#   ja/nein/tnz         → binäre Aspekte (QB5/1a, QB3/1b, Abrechnung)
#   offen               → noch nicht eingeschätzt / nur MD final bewertbar
_ANSWER_STATUS = (
    "('erfuellt','teilweise','offen','nicht_zutreffend',"
    "'A','B','C','D','entfaellt','ja','nein','tnz')"
)


class ReadinessAssessment(Base):
    __tablename__ = "readiness_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Nicht erratbares, öffentliches Kennzeichen für URLs (statt der laufenden id,
    # die global zählt und zu Manipulationsversuchen einlädt).
    public_token: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, default=lambda: uuid4().hex, nullable=False
    )

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("checklist_versions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    title: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Prüfjahr (#Versionierung): ordnet den Check einem Jahr zu, damit Dienste
    # prognostisch jedes Jahr einen Check fahren und Verlauf/Verbesserungen
    # vergleichen können. Explizit wählbar, vorbelegt mit dem aktuellen Jahr.
    pruefjahr: Mapped[int] = mapped_column(
        Integer, nullable=False, default=lambda: datetime.utcnow().year
    )

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="in_progress"
    )

    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"status IN {_ASSESSMENT_STATUS}",
            name="ck_readiness_assessment_status",
        ),
        Index("ix_readiness_assessments_org_status", "org_id", "status"),
        Index("ix_readiness_assessments_org_pruefjahr", "org_id", "pruefjahr"),
    )


class ReadinessAnswer(Base):
    __tablename__ = "readiness_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    assessment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("readiness_assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("checklist_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(String(20), nullable=False)

    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    # "D nie nur wegen fehlender Doku": bei C/D-Einstufung markiert, ob bereits
    # negative Folgen für die versorgte Person eingetreten sind (→ D) oder nur Risiko (→ C).
    negative_folgen: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    answered_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
    )

    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"status IN {_ANSWER_STATUS}",
            name="ck_readiness_answer_status",
        ),
        UniqueConstraint(
            "assessment_id", "item_id", name="uq_answer_assessment_item"
        ),
    )


class ReadinessAnswerEvidence(Base):
    __tablename__ = "readiness_answer_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    answer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("readiness_answers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    document_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    __table_args__ = (
        UniqueConstraint("answer_id", "document_id", name="uq_evidence_answer_document"),
    )
