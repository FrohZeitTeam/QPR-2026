"""Personalstamm eines Dienstes (Mitarbeitende + Rollen/Qualifikationen).

NICHT zu verwechseln mit `User` (App-Logins). StaffMember bildet die im Dienst
beschäftigten Personen ab — Grundlage für Qualifikationsmatrix, Organigramm,
Dienst-/Tourenplan, Fortbildungsnachweise und die Funktionsträger in Dokumenten.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Erlaubte Funktionen/Rollen (Mehrfachauswahl je Person).
STAFF_FUNCTIONS = (
    "leitung",                 # verantwortliche Pflege-/Betreuungsleitung
    "stellv_leitung",
    "verantwortliche_fachkraft",
    "qmb",                     # Qualitätsmanagement-Beauftragte:r
    "hygiene_beauftragter",
    "ersthelfer",              # betriebliche:r Ersthelfer:in
    "datenschutzbeauftragter",
    "pflegefachkraft",
    "pflegehilfskraft",
    "betreuungskraft",         # § 53b SGB XI (v. a. 1b)
    "verwaltung",
)


class StaffMember(Base):
    __tablename__ = "staff_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    org_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )

    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Mehrfach-Funktionen (Teilmenge von STAFF_FUNCTIONS)
    functions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    primary_qualification: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qualification_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Weiterbildungs-/UE-Stunden (§ 71 Abs. 3: 460 UE Leitung; § 53b: 173 UE)
    weiterbildung_ue: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Zusatzqualifikationen: [{"title","year"?,"expiry"?}]
    additional_qualifications: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # Fortbildungshistorie: [{"theme","date","hours"?}]
    training_history: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    employment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()
