"""Audit-Log — Append-only-Protokoll aller datenrelevanten Aktionen.

Pflicht für DSGVO Art. 30 und Sozialdatenschutz. UPDATE/DELETE auf dieser
Tabelle sind via DB-Trigger hart blockiert — auch DB-Admins können den
Audit-Trail nicht still modifizieren.
"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    org_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )

    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Beliebige Detail-Felder. Keine Klartext-Geheimnisse hierein.
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )


# DDL-Listener: gleichzeitig mit der Tabelle (z. B. Base.metadata.create_all()
# in Tests) werden die Append-Only-Trigger angelegt. Die Migration 0002
# trägt sich zusätzlich für reale Postgres-Deploys ein.
_SQLITE_TRIGGERS = (
    "CREATE TRIGGER IF NOT EXISTS audit_log_no_update BEFORE UPDATE ON audit_logs "
    "BEGIN SELECT RAISE(ABORT, 'audit_logs ist append-only'); END;",
    "CREATE TRIGGER IF NOT EXISTS audit_log_no_delete BEFORE DELETE ON audit_logs "
    "BEGIN SELECT RAISE(ABORT, 'audit_logs ist append-only'); END;",
)

_PG_FN = """
CREATE OR REPLACE FUNCTION qpr_audit_log_immutable()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs ist append-only — UPDATE/DELETE verboten'
        USING ERRCODE = 'check_violation';
END;
$$ LANGUAGE plpgsql;
"""

_PG_TRIGGERS = (
    "DROP TRIGGER IF EXISTS audit_log_no_update ON audit_logs;",
    "CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_logs "
    "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();",
    "DROP TRIGGER IF EXISTS audit_log_no_delete ON audit_logs;",
    "CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_logs "
    "FOR EACH ROW EXECUTE FUNCTION qpr_audit_log_immutable();",
)


@event.listens_for(AuditLog.__table__, "after_create")
def _install_append_only_triggers(target, connection, **kw):
    dialect = connection.dialect.name
    if dialect == "sqlite":
        for stmt in _SQLITE_TRIGGERS:
            connection.exec_driver_sql(stmt)
    elif dialect == "postgresql":
        connection.exec_driver_sql(_PG_FN)
        for stmt in _PG_TRIGGERS:
            connection.exec_driver_sql(stmt)
