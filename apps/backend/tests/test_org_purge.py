"""Tests für app/services/org_service.purge_organization.

Schwerpunkt: DSGVO Art. 17 — die DB-Mutationen (Soft-Delete, Anonymisierung,
Audit-Eintrag) MÜSSEN auch dann persistiert sein, wenn das physische Löschen
einer Datei scheitert. Eine fehlgeschlagene Datei darf weder eine Exception
nach außen werfen noch andere Dateien überspringen.
"""

from __future__ import annotations

import uuid
from datetime import datetime

import pytest
from fastapi import HTTPException

from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User
from app.services import document_storage, org_service


# ─── Hilfsfunktionen ─────────────────────────────────────────────────────────


def _make_org(db) -> Organization:
    org = Organization(name="Purge-Org GmbH", pruefteil="1a")
    db.add(org)
    db.flush()
    return org


def _make_inhaber(db, org_id: int) -> User:
    user = User(
        org_id=org_id,
        email=f"inhaber+{uuid.uuid4().hex[:8]}@test.de",
        password_hash="x",
        first_name="In",
        last_name="Haber",
        role="inhaber",
    )
    db.add(user)
    db.flush()
    return user


def _make_document(db, org_id: int) -> tuple[Document, str]:
    """Legt ein Dokument mit echter physischer Storage-Datei an."""
    data = b"org-purge-test"
    storage_key, sha256, size = document_storage.save(org_id, "purge.txt", data)
    doc = Document(
        org_id=org_id,
        doc_type="sonstiges",
        title="Org-Purge-Test-Dok",
        original_filename="purge.txt",
        storage_key=storage_key,
        content_type="text/plain",
        size_bytes=size,
        sha256=sha256,
    )
    db.add(doc)
    db.flush()
    return doc, storage_key


# ─── Happy Path ──────────────────────────────────────────────────────────────


class TestPurgeOrganizationHappyPath:
    def test_falsche_confirmation_bricht_ab(self, db_session):
        org = _make_org(db_session)
        inhaber = _make_inhaber(db_session, org.id)
        db_session.commit()

        with pytest.raises(HTTPException) as exc:
            org_service.purge_organization(
                db_session, org_id=org.id, actor=inhaber, confirmation="löschen"
            )
        assert exc.value.status_code == 400

        # Org bleibt unverändert
        db_session.refresh(org)
        assert org.deleted_at is None

    def test_purge_markiert_org_und_user_und_audit(self, db_session):
        org = _make_org(db_session)
        inhaber = _make_inhaber(db_session, org.id)
        doc, storage_key = _make_document(db_session, org.id)
        db_session.commit()

        org_service.purge_organization(
            db_session, org_id=org.id, actor=inhaber, confirmation="LÖSCHEN"
        )

        # Org soft-deleted
        db_session.refresh(org)
        assert org.deleted_at is not None
        assert org.is_active is False

        # User anonymisiert
        db_session.refresh(inhaber)
        assert inhaber.is_active is False
        assert inhaber.deleted_at is not None
        assert inhaber.email.startswith("geloescht+")
        assert inhaber.password_hash == "PURGED"

        # Document soft-deleted, storage_key bleibt für spätere Karteileichen-Bereinigung
        db_session.refresh(doc)
        assert doc.deleted_at is not None
        assert doc.storage_key == storage_key

        # Audit-Eintrag vorhanden
        entry = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "org.delete", AuditLog.org_id == org.id)
            .one_or_none()
        )
        assert entry is not None
        assert entry.entity_type == "organization"
        assert entry.entity_id == org.id

        # Physische Datei wirklich entfernt (im Happy Path)
        physical_path = document_storage._base_dir() / storage_key
        assert not physical_path.exists()


# ─── Fehler-Pfad: Disk-Fehler beim Löschen ───────────────────────────────────


class TestPurgeOrganizationDiskFailure:
    def test_disk_fehler_beim_unlink_blockiert_dsgvo_nicht(self, db_session, monkeypatch):
        """Kernfall des Issues: schlägt das physische Löschen mit einer Exception
        fehl, MÜSSEN trotzdem Soft-Delete, Anonymisierung und Audit-Log
        persistiert sein. Die Funktion darf KEINE Exception nach außen werfen.
        """
        org = _make_org(db_session)
        inhaber = _make_inhaber(db_session, org.id)
        doc, storage_key = _make_document(db_session, org.id)
        db_session.commit()

        # Simuliere harten I/O-Fehler beim Löschen ALLER Dateien.
        def _boom(key: str) -> None:
            raise OSError("simulierter Disk-Fehler")

        monkeypatch.setattr(document_storage, "delete", _boom)

        # Darf NICHT raisen.
        org_service.purge_organization(
            db_session, org_id=org.id, actor=inhaber, confirmation="LÖSCHEN"
        )

        # Org als gelöscht markiert
        db_session.refresh(org)
        assert org.deleted_at is not None
        assert org.is_active is False

        # User anonymisiert
        db_session.refresh(inhaber)
        assert inhaber.password_hash == "PURGED"
        assert inhaber.email.startswith("geloescht+")

        # Document soft-deleted (storage_key bleibt — Karteileiche)
        db_session.refresh(doc)
        assert doc.deleted_at is not None
        assert doc.storage_key == storage_key

        # Audit-Eintrag MUSS vorhanden sein — sonst kein Nachweis für DSGVO
        entry = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "org.delete", AuditLog.org_id == org.id)
            .one_or_none()
        )
        assert entry is not None, "Audit-Eintrag fehlt trotz Disk-Fehler"

        # Physische Datei ist noch da — das ist OK, purge_service räumt sie nach.
        physical_path = document_storage._base_dir() / storage_key
        assert physical_path.exists(), (
            "Datei sollte noch da sein, da Unlink fehlschlug — "
            "Karteileiche für purge_service"
        )
        physical_path.unlink(missing_ok=True)

    def test_einzelner_dateifehler_stoppt_weitere_loeschungen_nicht(
        self, db_session, monkeypatch
    ):
        """Wenn EINE Datei nicht gelöscht werden kann, müssen die übrigen
        trotzdem versucht werden — Fehler darf die Schleife nicht abbrechen.
        """
        org = _make_org(db_session)
        inhaber = _make_inhaber(db_session, org.id)
        doc_a, key_a = _make_document(db_session, org.id)
        doc_b, key_b = _make_document(db_session, org.id)
        doc_c, key_c = _make_document(db_session, org.id)
        db_session.commit()

        original_delete = document_storage.delete
        calls: list[str] = []

        def _selective_boom(key: str) -> None:
            calls.append(key)
            if key == key_b:
                raise OSError("nur diese eine Datei kaputt")
            original_delete(key)

        monkeypatch.setattr(document_storage, "delete", _selective_boom)

        org_service.purge_organization(
            db_session, org_id=org.id, actor=inhaber, confirmation="LÖSCHEN"
        )

        # Alle drei Dateien wurden VERSUCHT zu löschen
        assert set(calls) == {key_a, key_b, key_c}

        # a und c sind weg, b bleibt als Karteileiche zurück
        base = document_storage._base_dir()
        assert not (base / key_a).exists()
        assert (base / key_b).exists()
        assert not (base / key_c).exists()

        # Alle Documents sind soft-deleted in DB
        for doc in (doc_a, doc_b, doc_c):
            db_session.refresh(doc)
            assert doc.deleted_at is not None

        # Cleanup
        (base / key_b).unlink(missing_ok=True)
