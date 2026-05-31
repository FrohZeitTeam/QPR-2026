"""MappeSnapshot — eingefrorener Stand der Pruefungsmappe als ZIP-Archiv (Issue #272).

Hintergrund
-----------
Inhaber wollen den aktuellen Stand der Pruefungsmappe als revisionsfesten
Snapshot ablegen — z.B. vor einer MD-Pruefung, vor groesseren Aenderungen
oder zum jaehrlichen Cut-Off. Der Snapshot ist read-only: er bewahrt die
Dokument-Bytes plus ein ``manifest.json`` mit Metadaten zum Erstellzeitpunkt.

Tenant-Isolation: org_id ist nicht-null, die ZIP-Datei liegt unter
``app/static/snapshots/{org_id}/{snapshot_id}.zip`` — Pfad wird vom Service
gesetzt, nie aus dem Request gelesen.

Auto-Rotation: pro Org sind max. 10 Snapshots erlaubt. Beim Erstellen eines
neuen Snapshots werden die aeltesten ueber das Limit hinaus geloescht
(``build_snapshot`` ruft ``_prune_old_snapshots`` auf).
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MappeSnapshot(Base):
    __tablename__ = "mappe_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    # Optionales Label (z.B. "Vor MD-Pruefung 2026"). Plain Text — keine HTML.
    label: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Relativer Storage-Pfad ab Repo-Root, z.B. "app/static/snapshots/42/17.zip".
    zip_path: Mapped[str] = mapped_column(String(512), nullable=False)

    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    item_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
