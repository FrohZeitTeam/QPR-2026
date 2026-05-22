"""OrgAgreement — versionierter Annahme-Nachweis für AVV/AGB/Datenschutz."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class OrgAgreement(Base):
    __tablename__ = "org_agreements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )

    doc_type: Mapped[str] = mapped_column(String(20), nullable=False)

    version: Mapped[str] = mapped_column(String(20), nullable=False)

    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    accepted_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "doc_type IN ('avv','agb','datenschutz')",
            name="ck_org_agreement_doc_type",
        ),
    )
