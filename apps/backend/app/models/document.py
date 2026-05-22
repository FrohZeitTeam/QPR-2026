from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

_QB_KEYS = "('QB1','QB2','QB3','QB4','QB5')"
_DOC_TYPES = (
    "('qm_handbuch','hygieneplan','dienstplan','fortbildungsnachweis',"
    "'pflegevertrag','pflegekonzept','beschwerdemanagement',"
    "'risikomanagement','sonstiges')"
)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    qb_key: Mapped[str | None] = mapped_column(String(8), nullable=True)

    doc_type: Mapped[str] = mapped_column(String(40), nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)

    uploaded_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Re-Render-Infos für generierte Dokumente
    generator_template_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    generator_context: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Mappen-Soll-Slot-Bindung (Phase 1) + Freigabe-Zeitpunkt
    slot_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    released_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"qb_key IS NULL OR qb_key IN {_QB_KEYS}",
            name="ck_document_qb_key",
        ),
        CheckConstraint(
            f"doc_type IN {_DOC_TYPES}",
            name="ck_document_doc_type",
        ),
        Index("ix_documents_org_qb_key", "org_id", "qb_key"),
        Index("ix_documents_org_valid_until", "org_id", "valid_until"),
        Index("ix_documents_org_slot_key", "org_id", "slot_key"),
    )
