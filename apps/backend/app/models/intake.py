"""Intake-Modelle — objektives Bestandsaufnahme-Frage-Modell (Redesign).

Global/Katalog-seitig: intake_questions → intake_options → intake_option_actions.
Tenant-scoped: intake_responses. Plus generischer Profil-Fakten-Speicher org_facts.

Additiv neben checklist_*/readiness_* — ein checklist_item OHNE intake_questions
bleibt „Legacy" (heutiges Rendering/Scoring), ein Item MIT intake_questions ist
„intake-migriert". Siehe docs/redesign-plan/01-architektur.md.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

_SIGNALS = "('stark','teil','offen','nz')"
_INPUT_KINDS = "('single','multi','scale','freetext_struct')"
_ACTION_KINDS = "('dokument','prozess','nachweis')"
_FACT_SOURCES = "('intake','stammdaten','staff','event','doc','manuell','inferiert')"
_CONFIDENCE = "('explizit','abgeleitet')"


class IntakeQuestion(Base):
    """Objektive Frage je checklist_item (1..n Fragen pro Item)."""

    __tablename__ = "intake_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("checklist_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_key: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    help_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    # single | multi | scale | freetext_struct
    input_kind: Mapped[str] = mapped_column(String(16), nullable=False, default="single")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # An welchen Profil-Fakt diese Antwort schreibt (org_facts.fact_key); optional.
    fact_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    __table_args__ = (
        CheckConstraint(f"input_kind IN {_INPUT_KINDS}", name="ck_intake_question_input_kind"),
        UniqueConstraint("item_id", "question_key", name="uq_intake_question_item_key"),
    )


class IntakeOption(Base):
    """Fragenspezifische, neutrale Antwortoption (keine „Versager"-Option)."""

    __tablename__ = "intake_options"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("intake_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_key: Mapped[str] = mapped_column(String(40), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    # stark | teil | offen | nz  (Bereitschaftssignal — vom System, nicht vom Nutzer benotet)
    signal: Mapped[str] = mapped_column(String(8), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_default_nz: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    helptext: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint(f"signal IN {_SIGNALS}", name="ck_intake_option_signal"),
        UniqueConstraint("question_id", "option_key", name="uq_intake_option_question_key"),
    )


class IntakeOptionAction(Base):
    """Folge-Aktion je Option: erzeugt/empfiehlt Dokument/Prozess/Nachweis."""

    __tablename__ = "intake_option_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    option_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("intake_options.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # dokument | prozess | nachweis
    action_kind: Mapped[str] = mapped_column(String(12), nullable=False)
    # dokument: <template_id> (lose Referenz auf document_generator.REGISTRY) | prozess: <Text> | nachweis: <was>
    target: Mapped[str] = mapped_column(String(120), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(f"action_kind IN {_ACTION_KINDS}", name="ck_intake_option_action_kind"),
    )


class IntakeResponse(Base):
    """Antwort eines Assessments auf eine intake_question (tenant-scoped)."""

    __tablename__ = "intake_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assessment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("readiness_assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("intake_questions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    selected_option_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scale_value: Mapped[int | None] = mapped_column(Integer, nullable=True)
    freetext: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Gecachtes Aggregat-Signal (Audit/Anzeige; Quelle bleibt die Optionswahl).
    derived_signal: Mapped[str | None] = mapped_column(String(8), nullable=True)
    answered_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("assessment_id", "question_id", name="uq_intake_response_assessment_question"),
    )


class OrgFact(Base):
    """Normalisierte Org-Wahrheit (key/value) für heimatlose & inferierte Fakten.

    Kein Ersatz der Primärtabellen — Single-Lookup-Sicht für die Regelschicht.
    """

    __tablename__ = "org_facts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    fact_key: Mapped[str] = mapped_column(String(64), nullable=False)
    value_json: Mapped[Any] = mapped_column(JSON, nullable=True)
    # intake | stammdaten | staff | event | doc | manuell | inferiert
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    source_ref_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # explizit | abgeleitet  (expliziter Nutzer-Override gewinnt gegen inferiert)
    confidence: Mapped[str] = mapped_column(String(8), nullable=False, default="explizit")
    # Menschenlesbare Begründung der Fakt-Herkunft (Transparenz §3.3); bei intake
    # z. B. „aus Frage QB5.3.1/qmb", bei abgeleiteten Fakten die Regel-reason.
    reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # Optionaler Selbst-Verweis auf den Nachfolge-Fakt-Stand (Vorbereitung einer
    # späteren History-Tabelle); bleibt in P1 stets NULL.
    superseded_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    valid_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(f"source IN {_FACT_SOURCES}", name="ck_org_fact_source"),
        CheckConstraint(f"confidence IN {_CONFIDENCE}", name="ck_org_fact_confidence"),
        UniqueConstraint("org_id", "fact_key", name="uq_org_fact_org_key"),
    )
