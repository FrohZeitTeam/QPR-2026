"""Purge-Service — Datenlöschung nach Aufbewahrungsfristen (Art. 5 Abs. 1 lit. e DSGVO).

Reine Funktion `purge(db, *, now=None) -> dict` — kein HTTP/IO außer Storage-Löschung.
Kann als Cron-Job via `python -m scripts.purge` ausgeführt werden (täglich empfohlen).

Umfang:
  - RefreshTokens:  Abgelaufene Tokens (expires_at < now) sowie widerrufene Tokens,
                    deren revoked_at-Zeitstempel älter als refresh_token_retention_days
                    ist, werden hard-gelöscht.
  - Dokumente:      Nur bereits SOFT-DELETETE Dokumente (deleted_at < now -
                    soft_delete_retention_days) werden physisch via
                    document_storage.delete() entfernt und aus der DB gelöscht.
  - User-Anonymisierung: Derzeit nicht implementiert. Anforderung dokumentiert für
                    zukünftige Phase (z. B. deleted_at-User nach X Jahren pseudonymisieren).

Abgrenzung „Einfrieren" vs. „Löschen" (WICHTIG):
  Dieser Service entfernt KEINE aktiven Dokumente. Wird ein Konto nur eingefroren
  bzw. läuft das Abo aus (is_active=False / subscription_status), bleiben dessen
  Dokumente revisionssicher verwahrt — sie sind hier nicht soft-deleted und werden
  daher NICHT angefasst. Das physische Löschen der (sonst revisionssicher
  verwahrten) Dokumente passiert ausschließlich bei einer echten Konto-Löschung
  (Art. 17 DSGVO) in `org_service.purge_organization`; dort werden die Dateien
  physisch entfernt und die Zeilen soft-deleted — dieser Cron räumt danach nur die
  Karteileichen (DB-Zeilen) nach Fristablauf ab.

Rückgabe: {"refresh_tokens": n, "documents": m}
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.chat_conversation import ChatConversation
from app.models.document import Document
from app.models.refresh_token import RefreshToken
from app.services import document_storage


# DSGVO-Mindestlimit fuer KI-Dialoge mit ggf. PII (Klientennamen, Diagnosen).
# Ueber dieses Default-Limit hinaus halten wir Chat-Verlaeufe nicht vor.
CHAT_RETENTION_DAYS = 180


def purge(db: Session, *, now: datetime | None = None) -> dict[str, Any]:
    """Führt die Aufbewahrungsbereinigung durch.

    Args:
        db:  SQLAlchemy-Session (wird committed, aber NICHT geschlossen).
        now: Referenzzeitpunkt (default: datetime.utcnow()). Für Tests überschreibbar.

    Returns:
        {"refresh_tokens": n, "documents": m, "chat_conversations": c}
        mit den Anzahlen gelöschter Einträge.
    """
    if now is None:
        now = datetime.utcnow()

    n_tokens = _purge_refresh_tokens(db, now)
    n_docs = _purge_documents(db, now)
    n_chats = purge_old_chat_conversations(
        db, retention_days=CHAT_RETENTION_DAYS, now=now,
    )

    return {
        "refresh_tokens": n_tokens,
        "documents": n_docs,
        "chat_conversations": n_chats,
    }


def purge_old_chat_conversations(
    db: Session,
    *,
    retention_days: int = CHAT_RETENTION_DAYS,
    now: datetime | None = None,
) -> int:
    """Loescht ChatConversations + Cascade-ChatMessages, deren ``updated_at``
    aelter als ``retention_days`` ist.

    Hintergrund (DSGVO)
    -------------------
    In der Pflege-Domaene koennen Nutzer in KI-Dialogen Klientennamen,
    Diagnosen oder andere sensible Daten erwaehnen. Ohne diesen periodischen
    Cleanup wuerde die DB unbegrenzt als PII-Lager wachsen — ein klarer
    Verstoss gegen Art. 5 Abs. 1 lit. e DSGVO (Speicherbegrenzung).

    Implementierung
    ---------------
    ``ChatMessage`` ist via ``cascade="all, delete-orphan"`` an
    ``ChatConversation`` gebunden. Wir nutzen pro-Row-``db.delete()``,
    damit der ORM-Cascade greift — eine bulk ``query.delete()`` wuerde
    die Cascade ueberspringen und Karteileichen in ``chat_messages``
    hinterlassen (FK ``ondelete="CASCADE"`` greift erst beim Flush, aber
    nur, wenn die Session die Beziehung kennt).

    Args:
        db: SQLAlchemy-Session.
        retention_days: Aufbewahrungsfrist in Tagen (Default 180).
        now: Referenzzeitpunkt fuer Tests.

    Returns:
        Anzahl geloeschter Conversations (Cascade-Messages werden mitgezaehlt
        durch die Datenbank, nicht hier).
    """
    if now is None:
        now = datetime.utcnow()
    cutoff = now - timedelta(days=retention_days)

    conversations = (
        db.query(ChatConversation)
        .filter(ChatConversation.updated_at < cutoff)
        .all()
    )
    count = len(conversations)
    for conv in conversations:
        db.delete(conv)
    db.commit()
    return count


# ─── Interne Helfer ───────────────────────────────────────────────────────────


def _purge_refresh_tokens(db: Session, now: datetime) -> int:
    """Löscht abgelaufene und lang-widerrufene Refresh-Tokens.

    Kriterien (ODER-verknüpft):
    - expires_at < now            → Token ist schlicht abgelaufen.
    - revoked_at < now - refresh_token_retention_days
                                  → Token wurde widerrufen und die Aufbewahrungsfrist
                                    ist abgelaufen (Datensparsamkeit).
    """
    retention_cutoff = now - timedelta(days=settings.refresh_token_retention_days)

    tokens = (
        db.query(RefreshToken)
        .filter(
            (RefreshToken.expires_at < now)
            | (
                RefreshToken.revoked_at.isnot(None)
                & (RefreshToken.revoked_at < retention_cutoff)
            )
        )
        .all()
    )

    count = len(tokens)
    for token in tokens:
        db.delete(token)
    db.commit()
    return count


def _purge_documents(db: Session, now: datetime) -> int:
    """Hard-löscht soft-deleted Dokumente nach Ablauf der Aufbewahrungsfrist.

    Greift auch Karteileichen aus org_service.purge_organization auf: dort
    werden Dateien NACH dem DB-Commit best-effort gelöscht; schlägt das
    Unlinken bei einem Disk-Fehler fehl, bleibt die Datei zurück (deleted_at
    ist aber bereits gesetzt). Dieser Job räumt sie nach Ablauf der
    Aufbewahrungsfrist nach.

    Ablauf:
    1. Physische Datei via document_storage.delete(storage_key) entfernen
       (best-effort — delete() ist bereits idempotent gegenüber fehlenden
       Dateien, fängt aber sonstige I/O-Fehler hier zusätzlich ab).
    2. DB-Zeile löschen.
    """
    cutoff = now - timedelta(days=settings.soft_delete_retention_days)

    docs = (
        db.query(Document)
        .filter(
            Document.deleted_at.isnot(None),
            Document.deleted_at < cutoff,
        )
        .all()
    )

    count = len(docs)
    for doc in docs:
        # Physische Datei zuerst entfernen (best-effort). Auch wenn storage_key
        # NOT NULL ist, defensiv gegen Altdaten/Imports prüfen.
        if doc.storage_key:
            try:
                document_storage.delete(doc.storage_key)
            except Exception:
                # Disk-Fehler hier darf den DB-Cleanup nicht blockieren —
                # wir wollen die Karteileiche zumindest aus der DB entfernen.
                pass
        db.delete(doc)
    db.commit()
    return count
