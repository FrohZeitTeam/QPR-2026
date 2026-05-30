"""MappeShare — signierter 7-Tage-Download-Link der Prüfungsmappe für den MD.

Ein Inhaber erzeugt einen Share, das Backend versendet eine E-Mail mit
einer URL ``…/mappe-share/{token}``. Beim Aufruf des Public-Endpoints wird
das Token validiert (Org-Zuordnung, Ablauf, Revoke) und das aktuelle
Prüfungsmappen-ZIP ausgeliefert. Jeder Download erhöht ``download_count``
und aktualisiert ``downloaded_at_last``; der erste Download wird zusätzlich
in ``downloaded_at_first`` festgehalten — Inhaber sehen so im UI „Wann hat
der MD den Link erstmals geöffnet?".
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MappeShare(Base):
    __tablename__ = "mappe_shares"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False)

    # secrets.token_urlsafe(48) → 64 Zeichen, kollisionsfrei genug für Public-URL.
    # NULLABLE seit Issue #240 — bei nicht-trusted Empfängern existiert das
    # Download-Token erst nach Klick auf den Confirm-Link, damit ein
    # Tippfehler keine Patientenmappe 7 Tage öffentlich macht.
    signed_token: Mapped[str | None] = mapped_column(
        String(128), unique=True, index=True, nullable=True,
    )

    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Zeitstempel des ERSTEN bzw. LETZTEN Downloads — Trust-Demo-Signal für den Inhaber.
    downloaded_at_first: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    downloaded_at_last: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    download_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0",
    )

    # Manuelles Widerrufen vor Ablauf (z. B. falsche E-Mail-Adresse).
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ── Two-Step-Confirm (Issue #240) ────────────────────────────────────────
    # Confirm-Token wird nur für nicht-trusted Empfänger gesetzt; Klick auf
    # den Confirm-Link generiert dann erst das echte signed_token und sendet
    # die finale Mail an die selbst-bestätigte Adresse.
    confirm_token: Mapped[str | None] = mapped_column(
        String(128), unique=True, index=True, nullable=True,
    )
    recipient_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ── Versand-Status (Issue #240) ──────────────────────────────────────────
    # Vorher: BG-Versand schluckt Exceptions stumm — der Inhaber sah „active"
    # obwohl die Mail nie rausging. Jetzt machen wir den tatsächlichen
    # SMTP-Status sichtbar (für UI + Audit-Wahrheit).
    email_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    email_failed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    email_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
