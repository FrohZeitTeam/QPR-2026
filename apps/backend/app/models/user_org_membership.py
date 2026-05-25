"""Multi-Org-Mitgliedschaften (#19).

Quelle der Wahrheit für „welcher User darf in welcher Org was". Ein User hat
i. d. R. eine Heim-Org (is_primary=True, = users.org_id) und kann zusätzliche
Mandanten-Orgs als Berater betreuen. Die aktive Org wird pro Request über den
X-Org-Id-Header gewählt und gegen diese Tabelle validiert (Tenant-Isolation).
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserOrgMembership(Base):
    __tablename__ = "user_org_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "org_id", name="uq_membership_user_org"),
        CheckConstraint(
            "role IN ('inhaber','qmb','pflegekraft','berater')",
            name="ck_membership_role",
        ),
    )
