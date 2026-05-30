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

from sqlalchemy import DateTime, ForeignKey, Integer, String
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
    signed_token: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False,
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

    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
