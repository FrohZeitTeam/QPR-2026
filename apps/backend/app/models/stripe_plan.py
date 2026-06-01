"""StripePlan — Katalog der angebotenen Abo-Pläne (Issue #13).

Hintergrund
-----------
Bislang war der Plan-Katalog implizit in ``app/core/settings.py`` verstreut
(``stripe_price_id``, ``stripe_price_id_multi`` etc.). Mit Issue #13 wächst
das Angebot um einen **Flex-Plan (199 €/Monat, monatlich kündbar)**, und der
Self-Serve-Wechsel zwischen Plänen wird zur Marketing-Aussage. Damit
Frontend & Tests dieselbe Wahrheit über verfügbare Pläne haben (Preis,
Mindestlaufzeit, Stripe-Price-ID, Tier-Mapping), ziehen wir sie als
explizite Tabelle aus den Settings heraus.

Designentscheidungen
--------------------
* **Stripe bleibt Source of Truth** für die *Abrechnung* — wir spiegeln nur
  die für Anzeige/Routing relevanten Felder (Slug, Preis, Commitment,
  Tier-Mapping).
* **Slug** (``single``, ``multi``, ``flex``) ist der API-Schlüssel —
  Frontend referenziert Plans nie über die DB-ID, sondern den Slug.
* **active**: Soft-Deaktivierung eines Plans (vom Verkaufsprozess
  ausnehmen, ohne historische Abos zu brechen).
* **stripe_price_id NULL erlaubt**: Pläne können vor Stripe-Setup
  angekündigt werden (UI zeigt dann „Kontakt aufnehmen").
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StripePlan(Base):
    __tablename__ = "stripe_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Stabiler API-Schlüssel (``single`` | ``multi`` | ``flex``). UNIQUE damit
    # das Frontend ohne Race auf den Slug joinen kann.
    slug: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)

    # Anzeigename, z. B. „QPR-2026 Vollzugang (24 Monate)".
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    # subscription_tier, der bei aktivem Abo auf der Org gesetzt wird.
    # ``pro`` für Einzel/Flex, ``multi`` für Träger-Bündel.
    tier: Mapped[str] = mapped_column(String(32), nullable=False)

    # Preis in EUR (netto) — nur für Anzeige. Stripe rechnet selbst ab.
    price_eur: Mapped[int] = mapped_column(Integer, nullable=False)

    # Mindestlaufzeit in Monaten. ``0`` = monatlich kündbar (Flex).
    commitment_months: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Stripe-Preis-ID. NULL, solange noch nicht in Stripe konfiguriert —
    # der Plan ist dann lesbar, aber Checkout liefert 503.
    stripe_price_id: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Kurz-Beschreibung für die Preisseite (max ~ein Satz).
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Soft-Deaktivierung: ``False`` blendet den Plan aus dem Katalog aus.
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Sortier-Reihenfolge in der Preistabelle (kleiner = links).
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
