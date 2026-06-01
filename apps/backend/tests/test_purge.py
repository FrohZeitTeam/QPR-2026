"""Tests für app/services/purge_service.py.

Deckt ab:
  - Abgelaufene Refresh-Tokens werden gelöscht (expires_at in der Vergangenheit).
  - Lang-widerrufene Refresh-Tokens werden gelöscht (revoked_at + Frist abgelaufen).
  - Frische/aktive Tokens bleiben erhalten.
  - Soft-deleted Dokumente nach Aufbewahrungsfrist werden hard-gelöscht
    (DB-Zeile + physische Datei).
  - Noch-aktive und nicht-abgelaufene Daten bleiben unberührt.
  - Zähler-dict enthält korrekte Werte.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.core.settings import settings
from app.models.document import Document
from app.models.organization import Organization
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.services import document_storage
from app.services.purge_service import purge


# ─── Hilfsfunktionen ─────────────────────────────────────────────────────────


def _make_org(db) -> Organization:
    org = Organization(name="Purge-Test GmbH", pruefteil="1a")
    db.add(org)
    db.flush()
    return org


def _make_user(db, org_id: int) -> User:
    user = User(
        org_id=org_id,
        email=f"purge+{uuid.uuid4().hex[:8]}@test.de",
        password_hash="x",
        first_name="P",
        last_name="U",
        role="inhaber",
    )
    db.add(user)
    db.flush()
    return user


def _make_token(db, user_id: int, *, expires_at: datetime, revoked_at: datetime | None = None) -> RefreshToken:
    rt = RefreshToken(
        user_id=user_id,
        token_hash=uuid.uuid4().hex,
        family_id=uuid.uuid4().hex,
        expires_at=expires_at,
        revoked_at=revoked_at,
    )
    db.add(rt)
    db.flush()
    return rt


def _make_document(db, org_id: int, *, deleted_at: datetime | None = None) -> tuple[Document, Path]:
    """Legt ein Dokument mit echter physischer Storage-Datei an."""
    data = b"purge-test-content"
    storage_key, sha256, size = document_storage.save(org_id, "purge_test.txt", data)
    doc = Document(
        org_id=org_id,
        doc_type="sonstiges",
        title="Purge-Test-Dokument",
        original_filename="purge_test.txt",
        storage_key=storage_key,
        content_type="text/plain",
        size_bytes=size,
        sha256=sha256,
        deleted_at=deleted_at,
    )
    db.add(doc)
    db.flush()
    physical_path = document_storage._base_dir() / storage_key
    return doc, physical_path


# ─── Refresh-Token-Tests ──────────────────────────────────────────────────────


class TestPurgeRefreshTokens:
    def test_expired_token_is_deleted(self, db_session):
        """Abgelaufener Token (expires_at in der Vergangenheit) wird entfernt."""
        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()
        expired = _make_token(db_session, user.id, expires_at=now - timedelta(hours=1))
        db_session.commit()

        result = purge(db_session, now=now)

        assert result["refresh_tokens"] >= 1
        remaining = db_session.query(RefreshToken).filter_by(id=expired.id).one_or_none()
        assert remaining is None

    def test_revoked_token_beyond_retention_is_deleted(self, db_session):
        """Widerrufener Token mit abgelaufener Aufbewahrungsfrist wird entfernt."""
        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()
        # revoked_at = retention_days + 1 Tag in der Vergangenheit
        old_revoked_at = now - timedelta(days=settings.refresh_token_retention_days + 1)
        # Token selbst noch nicht abgelaufen (expires_at in der Zukunft)
        token = _make_token(
            db_session,
            user.id,
            expires_at=now + timedelta(days=1),
            revoked_at=old_revoked_at,
        )
        db_session.commit()

        result = purge(db_session, now=now)

        assert result["refresh_tokens"] >= 1
        remaining = db_session.query(RefreshToken).filter_by(id=token.id).one_or_none()
        assert remaining is None

    def test_fresh_active_token_is_kept(self, db_session):
        """Frischer, nicht-abgelaufener, nicht-widerrufener Token bleibt erhalten."""
        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()
        fresh = _make_token(db_session, user.id, expires_at=now + timedelta(days=30))
        db_session.commit()

        result = purge(db_session, now=now)

        remaining = db_session.query(RefreshToken).filter_by(id=fresh.id).one_or_none()
        assert remaining is not None

    def test_recently_revoked_token_is_kept(self, db_session):
        """Kürzlich widerrufener Token (innerhalb der Frist) bleibt erhalten."""
        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()
        # revoked_at = nur 1 Tag alt (weit innerhalb der Aufbewahrungsfrist)
        recent_revoked_at = now - timedelta(days=1)
        token = _make_token(
            db_session,
            user.id,
            expires_at=now + timedelta(days=30),
            revoked_at=recent_revoked_at,
        )
        db_session.commit()

        purge(db_session, now=now)

        remaining = db_session.query(RefreshToken).filter_by(id=token.id).one_or_none()
        assert remaining is not None

    def test_counter_counts_correctly(self, db_session):
        """Zähler entspricht genau den gelöschten Tokens."""
        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()
        # 3 abgelaufene
        for _ in range(3):
            _make_token(db_session, user.id, expires_at=now - timedelta(hours=1))
        # 2 frische
        for _ in range(2):
            _make_token(db_session, user.id, expires_at=now + timedelta(days=30))
        db_session.commit()

        result = purge(db_session, now=now)
        assert result["refresh_tokens"] == 3


# ─── Dokument-Purge-Tests ─────────────────────────────────────────────────────


class TestPurgeDocuments:
    def test_old_soft_deleted_document_is_hard_deleted(self, db_session):
        """Soft-deleted Dokument nach Frist: DB-Zeile und Datei werden entfernt."""
        org = _make_org(db_session)
        now = datetime.utcnow()
        old_deleted_at = now - timedelta(days=settings.soft_delete_retention_days + 1)
        doc, physical_path = _make_document(db_session, org.id, deleted_at=old_deleted_at)
        db_session.commit()

        assert physical_path.exists(), "Physische Datei muss vor Purge existieren"

        result = purge(db_session, now=now)

        assert result["documents"] >= 1
        # DB-Zeile weg
        remaining = db_session.query(Document).filter_by(id=doc.id).one_or_none()
        assert remaining is None
        # Physische Datei weg
        assert not physical_path.exists(), "Physische Datei muss nach Purge gelöscht sein"

    def test_recently_soft_deleted_document_is_kept(self, db_session):
        """Kürzlich soft-deleted Dokument (innerhalb Frist) bleibt erhalten."""
        org = _make_org(db_session)
        now = datetime.utcnow()
        recent_deleted_at = now - timedelta(days=1)
        doc, physical_path = _make_document(db_session, org.id, deleted_at=recent_deleted_at)
        db_session.commit()

        purge(db_session, now=now)

        remaining = db_session.query(Document).filter_by(id=doc.id).one_or_none()
        assert remaining is not None
        assert physical_path.exists(), "Physische Datei darf noch nicht gelöscht sein"

        # Aufräumen
        physical_path.unlink(missing_ok=True)

    def test_active_document_not_deleted(self, db_session):
        """Aktives Dokument (kein deleted_at) bleibt unberührt."""
        org = _make_org(db_session)
        now = datetime.utcnow()
        doc, physical_path = _make_document(db_session, org.id, deleted_at=None)
        db_session.commit()

        purge(db_session, now=now)

        remaining = db_session.query(Document).filter_by(id=doc.id).one_or_none()
        assert remaining is not None

        # Aufräumen
        physical_path.unlink(missing_ok=True)

    def test_document_counter_is_correct(self, db_session):
        """Zähler für Dokumente ist korrekt."""
        org = _make_org(db_session)
        now = datetime.utcnow()
        old_deleted_at = now - timedelta(days=settings.soft_delete_retention_days + 1)

        # 2 alte soft-deleted
        for _ in range(2):
            doc, _ = _make_document(db_session, org.id, deleted_at=old_deleted_at)
        # 1 frisches soft-deleted (soll bleiben)
        fresh_doc, fresh_path = _make_document(
            db_session, org.id, deleted_at=now - timedelta(days=1)
        )
        db_session.commit()

        result = purge(db_session, now=now)
        assert result["documents"] == 2

        # Aufräumen
        fresh_path.unlink(missing_ok=True)


# ─── Gesamtrückgabe ───────────────────────────────────────────────────────────


def test_purge_returns_dict_with_both_counters(db_session):
    """purge() gibt immer ein dict mit refresh_tokens, documents und
    chat_conversations zurück."""
    result = purge(db_session)
    assert "refresh_tokens" in result
    assert "documents" in result
    assert "chat_conversations" in result
    assert isinstance(result["refresh_tokens"], int)
    assert isinstance(result["documents"], int)
    assert isinstance(result["chat_conversations"], int)


# ─── ChatConversations (DSGVO) ───────────────────────────────────────────────


class TestChatConversationCleanup:
    """KI-Chats koennen PII enthalten (Pflege-Domain: Klienten/Diagnosen).
    Ohne Retention waechst die DB unbegrenzt — Verstoss gegen Art. 5 Abs. 1
    lit. e DSGVO (Speicherbegrenzung). Wir kappen Default 180 Tage.
    """

    def test_alte_conversations_werden_geloescht(self, db_session):
        from app.models.chat_conversation import (
            ChatConversation,
            ChatMessage,
        )
        from app.services.purge_service import (
            CHAT_RETENTION_DAYS,
            purge_old_chat_conversations,
        )

        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()

        # Alt: 200 Tage alt -> Default 180 Tage -> wird geloescht
        old = ChatConversation(
            org_id=org.id, user_id=user.id, titel="alte Q&A",
            created_at=now - timedelta(days=200),
            updated_at=now - timedelta(days=200),
        )
        db_session.add(old)
        db_session.flush()
        db_session.add(ChatMessage(
            conversation_id=old.id, org_id=org.id, role="user",
            content="Klient Mueller hat Diabetes",
        ))

        # Frisch: 10 Tage alt -> bleibt
        fresh = ChatConversation(
            org_id=org.id, user_id=user.id, titel="frische Q&A",
            created_at=now - timedelta(days=10),
            updated_at=now - timedelta(days=10),
        )
        db_session.add(fresh)
        db_session.commit()

        n = purge_old_chat_conversations(
            db_session, retention_days=CHAT_RETENTION_DAYS, now=now,
        )
        assert n == 1
        remaining = db_session.query(ChatConversation).all()
        assert len(remaining) == 1
        assert remaining[0].titel == "frische Q&A"
        # Cascade: Messages der alten Conv sind weg
        msgs = db_session.query(ChatMessage).all()
        assert all(m.conversation_id != old.id for m in msgs)

    def test_purge_zaehlt_chat_conversations(self, db_session):
        from app.models.chat_conversation import ChatConversation

        org = _make_org(db_session)
        user = _make_user(db_session, org.id)
        now = datetime.utcnow()

        for i in range(3):
            db_session.add(ChatConversation(
                org_id=org.id, user_id=user.id, titel=f"old-{i}",
                created_at=now - timedelta(days=400),
                updated_at=now - timedelta(days=400),
            ))
        db_session.commit()

        result = purge(db_session, now=now)
        assert result["chat_conversations"] == 3
