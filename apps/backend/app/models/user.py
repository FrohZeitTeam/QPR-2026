from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # Nullable: Google-Nutzer haben kein Passwort (Login per ID-Token). Bei
    # Passwort-Konten weiterhin gesetzt. Ein Google-Nutzer kann später per
    # „Passwort vergessen" ein Passwort setzen (dann auch Passwort-Login möglich).
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Anmeldeweg: 'password' (E-Mail+Passwort) oder 'google' (Sign in with Google).
    auth_provider: Mapped[str] = mapped_column(
        String(20), default="password", server_default="password", nullable=False
    )
    # Google-Subject (stabile Nutzer-ID aus dem ID-Token), für Verknüpfung/Audit.
    google_sub: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)

    verified_email_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    role: Mapped[str] = mapped_column(String(20), nullable=False)

    # Globales R&D-Admin-Flag (NICHT die org-Rolle "inhaber"). Bewusst getrennt:
    # `role=inhaber` hat JEDER Org-Kunde — `is_admin=true` nur die R&D-Whitelist
    # aus services/admin_bootstrap.py (ENV-gesteuert, Bootstrap beim App-Start).
    is_admin: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=sa.false(), default=False
    )

    # Brute-Force-Schutz: bei fortlaufenden Fehlversuchen wird der Account
    # für eine konfigurierbare Dauer gesperrt; Reset bei erfolgreichem Login.
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Onboarding-Coach (#232): Walkthrough nach erstem Login. Sobald der/die
    # Nutzer:in „Nicht mehr zeigen" klickt, wird das Flag dauerhaft true.
    onboarding_coach_dismissed: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )

    # Tutorial-Wizard (#299): persistierter Wizard-Status nach Erst-Login.
    # `tutorial_use_case` ist einer der Slugs (md-prep | compliance-laufend |
    # konkrete-frage | vorlagen | alles) — Validation server-seitig in der
    # Pydantic-Schema-Klasse, nicht per CHECK-Constraint (Use-Cases sind noch
    # in Bewegung). Reset-Mode setzt alle drei Felder zurück.
    tutorial_completed: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa.false(), nullable=False
    )
    tutorial_use_case: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tutorial_completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # MD-Stichtag-Funnel (T-30/T-14/T-7/T-1 vor 1.7.2026). Default true: alle
    # bestehenden User bekommen die Erinnerungen, bis sie via /api/me/email-prefs
    # explizit absagen. Transaktionale Mails sind unberuehrt (eigene Pfade).
    receive_md_funnel: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=sa.true(), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("org_id", "email", name="uq_user_org_email"),
        CheckConstraint(
            "role IN ('inhaber','qmb','pflegekraft')", name="ck_user_role"
        ),
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()
