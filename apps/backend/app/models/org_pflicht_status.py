"""Status pro Pflicht pro Org (Issue #246) — Atlas-Status-Modell.

Der qm-research-Atlas ist read-only (Schema-/Inhalte aus VERSION-Pin).
Status pro Org wird HIER gespeichert, mit voller Transparenz nach ADR 0004:
- status_quelle (inferenz/manuell/dokument-import/ki-dialog/default)
- ueberschrieben_durch + ueberschrieben_am (Override-Trail)
- jedes Override wird zusätzlich in org_pflicht_status_history geloggt
  (Append-Only-Audit analog audit_logs)
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Index, JSON, Date, DateTime, ForeignKey, Integer, String, Text,
    UniqueConstraint, event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class OrgPflichtStatus(Base):
    """Aktueller Status einer Pflicht für eine Org. Ein Eintrag pro (org, pflicht_id).

    Issue #223 — Composite-Indexe für Atlas-Cockpit-Performance:
    - ix_org_pflicht_status_org_pflicht (org_id, pflicht_id) — Lookup pro
      Pflicht in einer Org (get(), upsert-Check, get_pflicht_detail).
    - ix_org_pflicht_status_org_quelle (org_id, status_quelle) — Filter z.B.
      „nur User-Overrides einer Org" für Score/Audit-Sweeps.
    Indexe werden in Migration 0051 angelegt und müssen hier (ORM-Modell)
    deklariert sein, damit `create_all()` in den SQLite-Tests sie kennt.
    """
    __tablename__ = "org_pflicht_status"
    __table_args__ = (
        UniqueConstraint("org_id", "pflicht_id", name="uq_org_pflicht"),
        Index("ix_org_pflicht_status_org_pflicht", "org_id", "pflicht_id"),
        Index("ix_org_pflicht_status_org_quelle", "org_id", "status_quelle"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True,
    )

    # Atlas-Pflicht-ID (String, kein FK — Atlas lebt nicht in der DB)
    pflicht_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # Aktueller Status. Bewusst KEIN SQL-Enum (Atlas-Schema kann sich erweitern,
    # CHECK-Constraint im Code, nicht in der DB-Schema).
    # erforderlich | erfuellt | nicht-erforderlich | anlassbezogen | klaerung-noetig | in-arbeit
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="klaerung-noetig")

    # Woher kommt der Status?
    # inferenz | manuell | dokument-import | ki-dialog | default
    status_quelle: Mapped[str] = mapped_column(String(40), nullable=False, default="default")

    # Override-Tracking (ADR 0004 Grundprinzip 2: Inferenz ist Empfehlung, User kann jederzeit überschreiben)
    ueberschrieben_durch: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    ueberschrieben_am: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Issue #223 — Beziehung zu User für N+1-Vermeidung in den Cockpit-
    # Endpunkten. Per Default lazy='select' (also kein implizites JOIN),
    # die Atlas-Endpoints opt-in'en explizit via `selectinload(user_override)`,
    # damit z.B. Score-Sweeps die Email-Auflösung in EINEM zusätzlichen
    # SELECT ... WHERE users.id IN (...) erledigen — statt N Single-Row-
    # Queries (wie der manuelle Sweep im History-Endpoint).
    user_override = relationship(
        "User",
        primaryjoin="OrgPflichtStatus.ueberschrieben_durch == User.id",
        foreign_keys=[ueberschrieben_durch],
        lazy="select",
        viewonly=True,
    )

    # Wann ist die nächste Aktion fällig? (z.B. jährliche Auffrischung)
    naechste_pruefung: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)

    # IDs der hinterlegten Nachweis-Dokumente (Atlas-Pflichten haben pflicht.nachweis.typ)
    dokumente_links: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)

    # Freitext-Notiz vom QMB / Inhaber
    notiz: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False,
    )


class OrgPflichtStatusHistory(Base):
    """Append-Only-Audit-Trail für jeden Status-Wechsel.
    Bei jedem upsert/override wird der ALTE Zustand hierhin gespiegelt
    (vom Repository-Layer, BEVOR das Update geschrieben wird)."""
    __tablename__ = "org_pflicht_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Verweis auf die Status-Zeile (kann gelöscht werden bei Org-Löschung — SET NULL)
    org_pflicht_status_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("org_pflicht_status.id", ondelete="SET NULL"), nullable=True, index=True,
    )

    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    pflicht_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # Alter Zustand (vor dem Übergang)
    alt_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    alt_status_quelle: Mapped[str | None] = mapped_column(String(40), nullable=True)

    # Neuer Zustand (nach dem Übergang)
    neu_status: Mapped[str] = mapped_column(String(40), nullable=False)
    neu_status_quelle: Mapped[str] = mapped_column(String(40), nullable=False)

    # Wer hat das gemacht?
    geaendert_durch: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    # Grund/Kontext (z.B. "Bestätigt nach Dokument-Import" oder "Override nach KI-Dialog")
    grund: Mapped[str | None] = mapped_column(Text, nullable=True)

    geaendert_am: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True,
    )


# Append-Only-Trigger analog audit_logs — UPDATE/DELETE auf History-Tabelle blockiert.
_SQLITE_TRIGGERS = (
    "CREATE TRIGGER IF NOT EXISTS org_pflicht_status_history_no_update BEFORE UPDATE ON org_pflicht_status_history "
    "BEGIN SELECT RAISE(ABORT, 'org_pflicht_status_history ist append-only'); END;",
    "CREATE TRIGGER IF NOT EXISTS org_pflicht_status_history_no_delete BEFORE DELETE ON org_pflicht_status_history "
    "BEGIN SELECT RAISE(ABORT, 'org_pflicht_status_history ist append-only'); END;",
)

_PG_TRIGGERS = (
    "DROP TRIGGER IF EXISTS org_pflicht_status_history_no_update ON org_pflicht_status_history;",
    "CREATE TRIGGER org_pflicht_status_history_no_update BEFORE UPDATE ON org_pflicht_status_history "
    "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();",
    "DROP TRIGGER IF EXISTS org_pflicht_status_history_no_delete ON org_pflicht_status_history;",
    "CREATE TRIGGER org_pflicht_status_history_no_delete BEFORE DELETE ON org_pflicht_status_history "
    "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();",
)


@event.listens_for(OrgPflichtStatusHistory.__table__, "after_create")
def _install_history_append_only_triggers(target, connection, **kw):
    dialect = connection.dialect.name
    if dialect == "sqlite":
        for stmt in _SQLITE_TRIGGERS:
            connection.exec_driver_sql(stmt)
    elif dialect == "postgresql":
        # qpr_audit_log_immutable() wird bereits beim audit_logs-Create angelegt
        for stmt in _PG_TRIGGERS:
            connection.exec_driver_sql(stmt)
