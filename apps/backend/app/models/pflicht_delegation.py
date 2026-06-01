"""PflichtDelegation — Pflicht-Delegation an MA mit Self-Service-Upload (Issue #260).

Eine Delegation verknuepft eine Atlas-Pflicht mit einer:m Mitarbeiter:in.
Beim Anlegen wird ein 32-Hex-Token erzeugt, das im Self-Service-Upload-Link
landet. Die MA kann OHNE Vollkonto-Login eine Datei hochladen — der Token
ist der einzige Authentifizierungs-Anker (gueltig 14 Tage ab ``erstellt_am``).

Tenant-Isolation
----------------
``org_id`` wird im API-Layer (mutierende Endpoints) IMMER aus ``ctx.org_id``
gelesen — NIE aus Body/Path/Query. Auf den oeffentlichen Token-Endpoints
ist die Delegations-Zeile selbst der Tenant-Anchor: ``org_id`` wird aus der
Zeile entnommen, niemals aus dem Request abgeleitet. Der Token ist UNIQUE
und 128 Bit zufaellig, sodass Token-Erraten praktisch ausgeschlossen ist.

Status-Maschine
---------------
``offen``        — angelegt, E-Mail-Link verschickt (Default)
``hochgeladen``  — MA hat Datei hochgeladen, wartet auf QMB-Bestaetigung
``bestaetigt``   — QMB hat ``dokument_id`` finalisiert

``pflicht_id`` ist ein freier Atlas-String — KEIN DB-FK (Atlas liegt nicht
in der DB; Format-/Laengen-Validierung erfolgt im API-Layer).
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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


# Gueltigkeit des Token-Links (in Tagen). Nach Ablauf liefert resolve_by_token
# None — Status-Wechsel ist nicht moeglich, MA-Upload wird mit 410 abgelehnt.
DELEGATION_TOKEN_TTL_DAYS = 14


class PflichtDelegation(Base):
    __tablename__ = "pflicht_delegations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    pflicht_id: Mapped[str] = mapped_column(String(120), nullable=False)

    mitarbeiter_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("staff_members.id", ondelete="CASCADE"),
        nullable=False,
    )

    # 32 hex chars (uuid4.hex). UNIQUE — Token ist der einzige Auth-Anker
    # fuer die public Endpoints, daher MUSS er ueber alle Orgs hinweg
    # eindeutig sein.
    upload_token: Mapped[str] = mapped_column(String(32), nullable=False)

    status: Mapped[str] = mapped_column(
        String(16), default="offen", nullable=False,
    )

    erstellt_am: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    erstellt_durch: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    hochgeladen_am: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    bestaetigt_am: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    bestaetigt_durch: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    dokument_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('offen','hochgeladen','bestaetigt')",
            name="ck_pflicht_delegations_status",
        ),
        UniqueConstraint(
            "upload_token", name="uq_pflicht_delegations_upload_token",
        ),
        Index("ix_pflicht_delegations_org_id", "org_id"),
        Index(
            "ix_pflicht_delegations_org_status", "org_id", "status",
        ),
        Index(
            "ix_pflicht_delegations_mitarbeiter", "mitarbeiter_id",
        ),
    )
