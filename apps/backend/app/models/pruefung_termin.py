"""PruefungTermin — der nächste (angekündigte) MD-Prüfungstermin einer Org.

Prüfmodus v0 (Produktplan §3.4 / UI/UX-Plan U2): die Org pflegt ihren
Prüfungstermin; das Lage-Aggregat (`GET /api/pruefung/lage`) rechnet darauf
Countdown und Fälligkeiten bis zum Termin. Pro Org existiert maximal ein
Termin (UNIQUE org_id) — die Historie vergangener Prüfungen ist bewusst
NICHT Teil von v0 (kommt mit den lage_snapshots in Stufe 1, B4).

Haftungslinie: der Termin steuert nur Erinnerungen und Sichten — niemals
eine Bestehens-Prognose.
"""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PruefungTermin(Base):
    __tablename__ = "pruefung_termine"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Der angekündigte/erwartete Prüfungstermin (MD kündigt Regelprüfungen
    # einen Tag vorher an — viele Dienste kennen aber ihr Prüfungsfenster).
    termin: Mapped[date] = mapped_column(Date, nullable=False)
    notiz: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        UniqueConstraint("org_id", name="uq_pruefung_termin_org"),
    )
