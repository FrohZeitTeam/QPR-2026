"""MitarbeiterWeiterbildung — Tracker für jährliche Pflicht-Weiterbildungen.

Hintergrund (Issue #275)
------------------------
Ambulante Pflegedienste müssen für ihr Personal jährlich Pflicht-Schulungen
nachweisen — typisch:

  - Erste-Hilfe-Kurs (idR alle 2 Jahre auffrischen)
  - Hygiene-Schulung (jährlich, MedHygV §23 IfSG)
  - Brandschutz-Unterweisung
  - Datenschutz (DSGVO Art. 39)

Diese Tabelle ist bewusst getrennt vom ``training_history``-JSON-Feld in
``staff_members``: dort liegen die freiwillig dokumentierten Fortbildungen
(Themen, Stunden) — hier liegen die strukturierten Pflicht-Nachweise mit
Ablaufdatum, damit Cockpit-Alerts + Auto-Pilot zuverlässig fällige Termine
melden können.

Tenant-Isolation
----------------
``org_id`` ist nicht-null und wird im API-Layer aus ``ctx.org_id`` gesetzt
(nie aus dem Request-Body). FK auf ``staff_members.id`` mit ON DELETE CASCADE
— wird ein Mitarbeiter gelöscht, verschwinden auch seine Weiterbildungs-
Einträge.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


# Erlaubte Weiterbildungs-Typen. Bewusst geschlossen, damit Alerts/Statistiken
# zuverlässig gruppieren können. „sonstige" als Auffangkategorie.
WEITERBILDUNGS_TYPEN = (
    "erste-hilfe",
    "hygiene",
    "brandschutz",
    "datenschutz",
    "sonstige",
)

# Extern auszustellende Nachweise (A6-Härtung): Ersthelfer- und Brandschutzhelfer-
# Ausbildungen dürfen nur durch ermächtigte externe Stellen bescheinigt werden
# (DGUV V1 § 26 / ASR A2.2). Für diese Typen verlangt die API einen hinterlegten
# externen Nachweis (Upload/Link) — eine interne Selbstbescheinigung genügt nicht.
EXTERN_WEITERBILDUNGS_TYPEN = (
    "erste-hilfe",
    "brandschutz",
)


class MitarbeiterWeiterbildung(Base):
    __tablename__ = "mitarbeiter_weiterbildungen"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    mitarbeiter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("staff_members.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    # Typ der Pflicht-Weiterbildung — Enum-Wert siehe ``WEITERBILDUNGS_TYPEN``.
    weiterbildungs_typ: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    # Wann absolviert (Pflichtfeld) und bis wann gültig (Pflichtfeld).
    # ``gueltig_bis`` ist der Anker für Alerts + Auto-Pilot-Reminder.
    absolviert_am: Mapped[date] = mapped_column(Date, nullable=False)
    gueltig_bis: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # Optionaler Nachweis (z.B. Teilnahmebescheinigung). Plain URL/Pfad-String.
    nachweis_datei_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Optionale Freitext-Notiz (Anbieter, Trainer:in, Bemerkung).
    notiz: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False,
    )
