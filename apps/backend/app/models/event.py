"""Event- und Risikolog-Modelle.

events: Erfassung von Ereignissen/Vorfällen im Pflegebetrieb.
event_actions: Maßnahmen zu einem Ereignis.

Datenschutzhinweis: sample_person_ref enthält ausschließlich Pseudonyme
(z.B. "Person 3") — KEINE Klardaten (Namen, Geburtsdaten, IDs) speichern.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

_QB_KEYS = "('QB1','QB2','QB3','QB4','QB5')"

_EVENT_TYPES = (
    "('sturz','beschwerde','gewalt_vernachlaessigung','medikationsfehler',"
    "'dekubitus','infektion','beinahe_ereignis','sonstiges')"
)

_SEVERITY_VALUES = "('niedrig','mittel','hoch','kritisch')"

_STATUS_VALUES = "('offen','in_bearbeitung','erledigt')"


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(String(40), nullable=False)

    severity: Mapped[str] = mapped_column(String(10), nullable=False)

    occurred_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # PSEUDONYM — z.B. "Person 3". Niemals Klardaten (Name, Geburtsdatum, etc.) eintragen.
    sample_person_ref: Mapped[str | None] = mapped_column(String(40), nullable=True)

    qb_key: Mapped[str | None] = mapped_column(String(8), nullable=True)

    title: Mapped[str] = mapped_column(String(200), nullable=False)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="offen"
    )

    reported_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"event_type IN {_EVENT_TYPES}",
            name="ck_event_event_type",
        ),
        CheckConstraint(
            f"severity IN {_SEVERITY_VALUES}",
            name="ck_event_severity",
        ),
        CheckConstraint(
            f"status IN {_STATUS_VALUES}",
            name="ck_event_status",
        ),
        CheckConstraint(
            f"qb_key IS NULL OR qb_key IN {_QB_KEYS}",
            name="ck_event_qb_key",
        ),
        Index("ix_events_org_status", "org_id", "status"),
        Index("ix_events_org_occurred_at", "org_id", "occurred_at"),
    )


class EventAction(Base):
    __tablename__ = "event_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    event_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    action_text: Mapped[str] = mapped_column(Text, nullable=False)

    responsible_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
    )

    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    done_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    result_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
