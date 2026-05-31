from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String(200), nullable=False)

    # Prüfteil des QPR-Instruments: 1a (ambulant) oder 1b (stationär)
    pruefteil: Mapped[str] = mapped_column(String(2), nullable=False)

    ik_number: Mapped[str | None] = mapped_column(String(20), nullable=True)

    street: Mapped[str | None] = mapped_column(String(255), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    country: Mapped[str] = mapped_column(String(2), default="DE", nullable=False)

    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Eigenes Logo als Data-URL (data:image/...;base64,…) für generierte PDFs.
    logo_data_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── Cockpit-Branding (Issue #264) ───────────────────────────────────────
    # Im Gegensatz zu logo_data_url (Data-URL, PDF-Embedding) speichern wir hier
    # eine Datei-Referenz unter app/static/branding/{org_id}/…
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    primary_color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    secondary_color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    header_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    footer_text: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Leistungsspektrum-Flags (1a): blenden Spezial-Prüfaspekte ein/aus.
    # Default False → die meisten Dienste sehen QB3.2 (AKI)/QB3.3 (pHKP) NICHT.
    offers_aki: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    offers_phkp: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ── Erweiterte Stammdaten ────────────────────────────────────────────────
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rechtsform: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ust_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    register_no: Mapped[str | None] = mapped_column(String(100), nullable=True)
    manager_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dsb_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dsb_contact: Mapped[str | None] = mapped_column(String(255), nullable=True)
    leitung_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    leitung_qualifikation: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    billing_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    billing_address: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # ── Funktionsträger & Versorgungsprofil (für Dokumentengenerierung) ──────
    traeger_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    leitung_mobil: Mapped[str | None] = mapped_column(String(50), nullable=True)
    stellv_leitung_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stellv_leitung_qualifikation: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hygiene_beauftragter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qmb_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    versorgungsgebiet: Mapped[str | None] = mapped_column(String(500), nullable=True)
    leistungsspektrum: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    pflegesoftware: Mapped[str | None] = mapped_column(String(255), nullable=True)

    subscription_tier: Mapped[str] = mapped_column(
        String(20), default="pilot", nullable=False
    )

    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ── Billing (Stripe) ─────────────────────────────────────────────────────
    # Eindeutigkeit + Lookup-Performance kommen aus dem partial-UNIQUE-Index
    # (s. __table_args__ unten, Issue #220) — ein zusätzlicher index=True wäre
    # redundant und würde nur Doppel-Pflege beim Schreiben kosten.
    stripe_customer_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # active | trialing | past_due | canceled | unpaid | incomplete | None
    subscription_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Vertragliche Mindestlaufzeit (Start + 24 Monate) — Kündigung läuft über uns.
    commitment_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ── Mehr-Standort / Träger-Bündel (#100) ─────────────────────────────────
    # Standort eines Trägers: zeigt auf die Träger-Org, die das Multi-Abo (199 €)
    # hält. Standorte sind über das aktive Multi-Abo des Trägers freigeschaltet
    # (kein Eigen-Abo). Träger selbst: parent_org_id = NULL.
    parent_org_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True, index=True
    )

    # Abmeldung von Lifecycle-/Funnel-Mails (transaktionale Mails sind unberührt).
    lifecycle_opt_out: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Opt-In ins öffentliche /siegel-Verzeichnis (Issue #230, SEO/Backlink-Strategie).
    # Default False — wir veröffentlichen NICHTS ungefragt. Toggle im Konto-Tab "Siegel".
    public_seal_optin: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, server_default=text("false")
    )

    # Personalstamm (Mitarbeitende des Dienstes) — speist Dokumentengenerierung.
    # Default lazy="select": die meisten Endpunkte (Profil, Billing, Catalog, …)
    # brauchen den Personalstamm NICHT — ein unbedingtes selectin würde bei jedem
    # Org-Load eine zweite Query feuern. Wer staff_members WIRKLICH braucht
    # (document_generator._build_context), lädt explizit per selectinload nach.
    staff_members = relationship(
        "StaffMember", cascade="all, delete-orphan"
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("pruefteil IN ('1a','1b')", name="ck_org_pruefteil"),
        # Partial-UNIQUE-Indexe (Issue #220): zwei Orgs dürfen NICHT denselben
        # Stripe-Customer/-Subscription halten — sonst wird das Webhook-Routing
        # via .first() nondeterministisch. NULL ist erlaubt (Orgs ohne Abo).
        # Sowohl Postgres als auch SQLite (>=3.8.0) unterstützen partial indexes.
        Index(
            "ix_orgs_stripe_customer_id",
            "stripe_customer_id",
            unique=True,
            postgresql_where=text("stripe_customer_id IS NOT NULL"),
            sqlite_where=text("stripe_customer_id IS NOT NULL"),
        ),
        Index(
            "ix_orgs_stripe_subscription_id",
            "stripe_subscription_id",
            unique=True,
            postgresql_where=text("stripe_subscription_id IS NOT NULL"),
            sqlite_where=text("stripe_subscription_id IS NOT NULL"),
        ),
    )
