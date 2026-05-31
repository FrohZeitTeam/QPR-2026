"""AutoPilotJob — geplanter QM-Routine-Lauf je Org (Issue #273).

Auto-Pilot-Jobs steuern, welche QM-Routinen das Backend periodisch fuer eine
Org automatisch erledigt. Pro ``(org_id, job_typ)`` gibt es maximal einen
Eintrag (UNIQUE) — der Inhaber kann ihn aktivieren/deaktivieren, aber nicht
versehentlich duplizieren.

Bedeutung der Felder
--------------------
- ``naechste_ausfuehrung``: Datum, an dem der tägliche Scheduler den Job das
  naechste Mal anfasst. Nach Erfolg setzt der Service ``letzte_ausfuehrung``
  und schiebt ``naechste_ausfuehrung`` um die Job-spezifische Periode weiter
  (DGUV-Aushaenge: +1 Jahr).
- ``aktiv``: pausierbar ohne Loeschen — der Job bleibt in der Liste sichtbar,
  wird aber vom Scheduler uebersprungen.

Tenant-Isolation: ``org_id`` wird immer aus ``ctx.org_id`` gesetzt; das API-
Layer akzeptiert keinen ``org_id``-Wert aus dem Request-Body.
"""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


JOB_TYPEN = (
    "dguv-aushaenge",
    "weiterbildungs-tracker",
    "update-push",
    "voice-memo",
)


class AutoPilotJob(Base):
    __tablename__ = "auto_pilot_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # 40 Zeichen reichen mit Puffer (laengster aktueller Typ = 22 Zeichen).
    job_typ: Mapped[str] = mapped_column(String(40), nullable=False)

    naechste_ausfuehrung: Mapped[date] = mapped_column(Date, nullable=False)
    letzte_ausfuehrung: Mapped[date | None] = mapped_column(Date, nullable=True)

    aktiv: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("org_id", "job_typ", name="uq_auto_pilot_jobs_org_typ"),
        CheckConstraint(
            "job_typ IN ('dguv-aushaenge','weiterbildungs-tracker',"
            "'update-push','voice-memo')",
            name="ck_auto_pilot_jobs_typ",
        ),
    )
