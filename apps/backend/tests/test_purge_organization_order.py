"""Tests fuer org_service.purge_organization — Issue #218.

Spezifischer Fokus (komplementaer zu test_org_purge.py):

1. **Reihenfolge / Atomaritaet (DSGVO Art. 17)**:
   Audit-Log + DB-Commit MUESSEN VOR document_storage.delete() erfolgen.
   Bei Disk-Fehler darf der Org-State (deleted_at, anonymisierte User,
   Audit-Eintrag) trotzdem konsistent persistiert sein — sonst zerstoeren wir
   Beweismittel ohne Audit-Spur.

2. **Idempotenz**:
   Ein 2. Aufruf auf eine bereits geloeschte Org ist ein No-Op (kein 2.
   Audit-Eintrag, keine weitere Storage-Delete-Action). Wichtig bei
   Doppelklick / Retry-After-500.

3. **Tenant-Isolation**:
   purge_organization(org_a) darf Daten von org_b NICHT anfassen.
"""

from __future__ import annotations

import uuid

import pytest

from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User
from app.services import document_storage, org_service


# ─── Helfer (lokal, damit unabhaengig von test_org_purge.py) ──────────────────


def _make_org(db, name: str = "Order-Test GmbH") -> Organization:
    org = Organization(name=name, pruefteil="1a")
    db.add(org)
    db.flush()
    return org


def _make_inhaber(db, org_id: int) -> User:
    user = User(
        org_id=org_id,
        email=f"inh+{uuid.uuid4().hex[:8]}@test.de",
        password_hash="x",
        first_name="In",
        last_name="Haber",
        role="inhaber",
    )
    db.add(user)
    db.flush()
    return user


def _make_document(db, org_id: int) -> tuple[Document, str]:
    data = b"order-test-content"
    storage_key, sha256, size = document_storage.save(
        org_id, "order.txt", data,
    )
    doc = Document(
        org_id=org_id,
        doc_type="sonstiges",
        title="Order-Test-Dok",
        original_filename="order.txt",
        storage_key=storage_key,
        content_type="text/plain",
        size_bytes=size,
        sha256=sha256,
    )
    db.add(doc)
    db.flush()
    return doc, storage_key


# ─── 1) Reihenfolge: Audit + Commit VOR Storage-Delete ───────────────────────


class TestPurgeOrganizationOrder:
    def test_audit_und_commit_vor_storage_delete(
        self, db_session, monkeypatch,
    ):
        """Wenn storage.delete() raised, MUSS der Audit-Eintrag bereits in der
        DB liegen — Beweis, dass commit() VOR dem unlink lief.
        """
        org = _make_org(db_session)
        inhaber = _make_inhaber(db_session, org.id)
        doc, storage_key = _make_document(db_session, org.id)
        db_session.commit()

        # Snapshot: VOR dem purge gibt es keinen org.delete-Audit-Eintrag.
        pre = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "org.delete", AuditLog.org_id == org.id)
            .count()
        )
        assert pre == 0

        # Beim Aufruf von storage.delete pruefen wir, dass der Audit-Eintrag
        # bereits sichtbar (committed) ist — d.h. die Reihenfolge stimmt.
        observed: dict[str, bool] = {"audit_visible_at_delete_time": False}

        def _spy_delete(key: str) -> None:
            # Frische Query: wenn der commit() bereits gelaufen ist, MUSS der
            # Audit-Eintrag sichtbar sein.
            count = (
                db_session.query(AuditLog)
                .filter(
                    AuditLog.action == "org.delete",
                    AuditLog.org_id == org.id,
                )
                .count()
            )
            observed["audit_visible_at_delete_time"] = count == 1
            raise OSError("simulierter Disk-Fehler nach Audit/Commit")

        monkeypatch.setattr(document_storage, "delete", _spy_delete)

        # Darf NICHT raisen — Storage-Delete ist best-effort NACH Commit.
        org_service.purge_organization(
            db_session, org_id=org.id, actor=inhaber, confirmation="LÖSCHEN",
        )

        # Reihenfolge bestaetigt: Audit war bereits sichtbar, als
        # storage.delete() aufgerufen wurde.
        assert observed["audit_visible_at_delete_time"], (
            "Audit-Eintrag war bei storage.delete() NICHT in der DB — "
            "Reihenfolge falsch (Issue #218)."
        )

        # DB-State trotz Storage-Fehler konsistent
        db_session.refresh(org)
        assert org.deleted_at is not None
        assert org.is_active is False

        db_session.refresh(doc)
        assert doc.deleted_at is not None
        # storage_key bleibt fuer Karteileichen-Bereinigung durch purge_service
        assert doc.storage_key == storage_key

        # Karteileiche: physische Datei noch da, weil unlink fehlschlug
        physical_path = document_storage._base_dir() / storage_key
        assert physical_path.exists()
        physical_path.unlink(missing_ok=True)


# ─── 2) Idempotenz: 2x Aufruf = OK (no-op beim zweiten Mal) ──────────────────


class TestPurgeOrganizationIdempotenz:
    def test_zweiter_aufruf_ist_noop(self, db_session):
        """Doppelklick / Retry-After-500: ein 2. Aufruf auf bereits geloeschte
        Org schreibt KEINEN 2. Audit-Eintrag, raised nicht und veraendert die
        Org nicht weiter.
        """
        org = _make_org(db_session)
        inhaber = _make_inhaber(db_session, org.id)
        _make_document(db_session, org.id)
        db_session.commit()

        # 1. Aufruf — legt Audit-Eintrag an, anonymisiert User etc.
        org_service.purge_organization(
            db_session, org_id=org.id, actor=inhaber, confirmation="LÖSCHEN",
        )

        # Snapshot nach 1. Aufruf
        db_session.refresh(org)
        first_deleted_at = org.deleted_at
        assert first_deleted_at is not None

        db_session.refresh(inhaber)
        first_email = inhaber.email
        assert first_email.startswith("geloescht+")

        audit_count_after_first = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "org.delete", AuditLog.org_id == org.id)
            .count()
        )
        assert audit_count_after_first == 1

        # 2. Aufruf — MUSS no-op sein.
        org_service.purge_organization(
            db_session, org_id=org.id, actor=inhaber, confirmation="LÖSCHEN",
        )

        # Audit-Eintrag wurde NICHT verdoppelt
        audit_count_after_second = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "org.delete", AuditLog.org_id == org.id)
            .count()
        )
        assert audit_count_after_second == 1, (
            "2. Aufruf hat einen zweiten Audit-Eintrag erzeugt — nicht idempotent"
        )

        # deleted_at wurde NICHT ueberschrieben
        db_session.refresh(org)
        assert org.deleted_at == first_deleted_at

        # User-Email wurde NICHT zu "geloescht+geloescht+..." re-anonymisiert
        db_session.refresh(inhaber)
        assert inhaber.email == first_email


# ─── 3) Tenant-Isolation: ctx.org_id wird respektiert ────────────────────────


class TestPurgeOrganizationTenantIsolation:
    def test_purge_einer_org_loescht_keine_fremden_daten(
        self, db_session, monkeypatch,
    ):
        """Daten einer anderen Org MUESSEN unangetastet bleiben."""
        org_a = _make_org(db_session, name="Org A")
        inhaber_a = _make_inhaber(db_session, org_a.id)
        doc_a, key_a = _make_document(db_session, org_a.id)

        org_b = _make_org(db_session, name="Org B")
        inhaber_b = _make_inhaber(db_session, org_b.id)
        doc_b, key_b = _make_document(db_session, org_b.id)
        db_session.commit()

        # storage.delete fuer Org A best-effort durchlassen
        original_delete = document_storage.delete
        deleted_keys: list[str] = []

        def _record_delete(key: str) -> None:
            deleted_keys.append(key)
            original_delete(key)

        monkeypatch.setattr(document_storage, "delete", _record_delete)

        org_service.purge_organization(
            db_session, org_id=org_a.id, actor=inhaber_a, confirmation="LÖSCHEN",
        )

        # Nur Org-A-Dokumente wurden physisch geloescht
        assert deleted_keys == [key_a]

        # Org A: voll geloescht/anonymisiert
        db_session.refresh(org_a)
        assert org_a.deleted_at is not None
        db_session.refresh(inhaber_a)
        assert inhaber_a.email.startswith("geloescht+")
        db_session.refresh(doc_a)
        assert doc_a.deleted_at is not None

        # Org B: voellig unberuehrt
        db_session.refresh(org_b)
        assert org_b.deleted_at is None
        assert org_b.is_active is True
        db_session.refresh(inhaber_b)
        assert inhaber_b.email == inhaber_b.email  # noqa: trivial — kein anonymisiert-Prefix
        assert not inhaber_b.email.startswith("geloescht+")
        assert inhaber_b.password_hash == "x"
        db_session.refresh(doc_b)
        assert doc_b.deleted_at is None

        # Physische Datei von Org B noch da
        base = document_storage._base_dir()
        assert (base / key_b).exists()

        # Kein Audit-Eintrag fuer Org B
        b_audit = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "org.delete", AuditLog.org_id == org_b.id)
            .count()
        )
        assert b_audit == 0

        # Cleanup
        (base / key_b).unlink(missing_ok=True)
