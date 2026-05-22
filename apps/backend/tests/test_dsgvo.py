"""DSGVO-Engineering-Bausteine — Tests (Art. 15/17/20/32 DSGVO, §84 SGB X).

Testet:
  1) GET /api/org/export   — Datenexport (Art. 15/20)
  2) POST /api/org/delete  — Org-Löschung/Purge (Art. 17)
  3) Verschlüsselung at-rest in document_storage (Art. 32)

Fixture-Konventionen:
  - client + onboarded_org: Org A (pruefteil=1a), Inhaber eingeloggt
  - second_org_client: Org B (pruefteil=1b), eigene Cookie-Jar
"""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

import pytest


# ─── Hilfs-Funktionen ────────────────────────────────────────────────────────


def _make_pdf() -> bytes:
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"


def _upload(client, *, data: bytes = None, title: str = "Test-Dokument",
            doc_type: str = "sonstiges", filename: str = "test.pdf",
            content_type: str = "application/pdf"):
    if data is None:
        data = _make_pdf()
    return client.post(
        "/api/documents",
        files={"file": (filename, io.BytesIO(data), content_type)},
        data={"title": title, "doc_type": doc_type},
    )


def _login_as(client, email: str, password: str = "verysecret123"):
    """Logout + Login als anderer User, gibt response zurück."""
    client.post("/auth/logout")
    return client.post("/auth/login", json={"email": email, "password": password})


def _invite_member(client, *, email: str, role: str, first_name: str = "Test",
                   last_name: str = "User"):
    return client.post(
        "/api/org/members/invite",
        json={
            "email": email,
            "password": "verysecret123",
            "first_name": first_name,
            "last_name": last_name,
            "role": role,
        },
    )


# ─── 1) DATENEXPORT (Art. 15/20) ─────────────────────────────────────────────


class TestOrgExport:
    """GET /api/org/export"""

    def test_export_returns_200_for_inhaber(self, client, onboarded_org):
        resp = client.get("/api/org/export")
        assert resp.status_code == 200, resp.text

    def test_export_has_required_sections(self, client, onboarded_org):
        resp = client.get("/api/org/export")
        body = resp.json()
        required = {
            "export_version", "exported_at", "org_id", "organization",
            "members", "documents", "events", "event_actions",
            "readiness_assessments", "readiness_answers",
            "readiness_answer_evidence", "audit_logs",
        }
        missing = required - set(body.keys())
        assert not missing, f"Fehlende Sektionen: {missing}"

    def test_export_contains_org_data(self, client, onboarded_org):
        resp = client.get("/api/org/export")
        body = resp.json()
        assert body["organization"]["name"] == "Pflegedienst Muster GmbH"
        assert body["organization"]["pruefteil"] == "1a"

    def test_export_contains_member(self, client, onboarded_org):
        resp = client.get("/api/org/export")
        body = resp.json()
        assert len(body["members"]) >= 1
        # Inhaber-Email prüfen
        emails = [m["email"] for m in body["members"]]
        assert "inhaber@muster.de" in emails

    def test_export_no_password_hash(self, client, onboarded_org):
        """password_hash darf NICHT im Export enthalten sein."""
        resp = client.get("/api/org/export")
        body = resp.json()
        raw = resp.text

        # Kein password_hash in den Member-Dicts
        for member in body["members"]:
            assert "password_hash" not in member, "password_hash im Export!"

        # Auch nicht irgendwo im JSON-Text
        assert "password_hash" not in raw
        assert "token_hash" not in raw

    def test_export_contains_uploaded_document(self, client, onboarded_org):
        content = b"Testinhalt fuer Export"
        up = _upload(client, data=content, title="Export-Dok")
        assert up.status_code == 201

        resp = client.get("/api/org/export")
        body = resp.json()
        assert len(body["documents"]) >= 1
        titles = [d["title"] for d in body["documents"]]
        assert "Export-Dok" in titles

    def test_export_document_has_no_file_content(self, client, onboarded_org):
        """Export enthält nur Metadaten — KEIN Dateiinhalt."""
        content = b"Sehr geheimer Inhalt"
        _upload(client, data=content)

        resp = client.get("/api/org/export")
        body = resp.json()
        # Der Dateiinhalt darf nicht im JSON stehen
        assert "Sehr geheimer Inhalt" not in resp.text
        # sha256 ist OK (kein Inhalt, nur Hash)
        for doc in body["documents"]:
            assert "sha256" in doc
            # storage_key wird NICHT exportiert (internes Implementierungsdetail)
            assert "storage_key" not in doc

    def test_export_contains_event(self, client, onboarded_org):
        """Angelegtes Event erscheint im Export."""
        ev = client.post(
            "/api/events",
            json={
                "event_type": "sturz",
                "severity": "mittel",
                "occurred_at": "2026-01-15T10:00:00",
                "title": "Sturz-Event-Export",
                "description": "Testbeschreibung",
            },
        )
        assert ev.status_code == 201, ev.text

        resp = client.get("/api/org/export")
        body = resp.json()
        titles = [e["title"] for e in body["events"]]
        assert "Sturz-Event-Export" in titles

    def test_export_contains_audit_log(self, client, onboarded_org):
        """Audit-Logs sind im Export enthalten."""
        resp = client.get("/api/org/export")
        body = resp.json()
        # Onboard + Export selbst erzeugen bereits Audit-Logs
        assert len(body["audit_logs"]) >= 1

    def test_export_only_inhaber_allowed(self, client, onboarded_org):
        """Pflegekraft bekommt 403."""
        _invite_member(client, email="pflege_export@muster.de", role="pflegekraft")
        _login_as(client, "pflege_export@muster.de")

        resp = client.get("/api/org/export")
        assert resp.status_code == 403, resp.text

    def test_export_qmb_forbidden(self, client, onboarded_org):
        """QMB bekommt ebenfalls 403."""
        _invite_member(client, email="qmb_export@muster.de", role="qmb")
        _login_as(client, "qmb_export@muster.de")

        resp = client.get("/api/org/export")
        assert resp.status_code == 403, resp.text

    def test_export_requires_auth(self, db_session):
        """Ohne Auth → 401."""
        from app.main import app
        from app.db.session import get_db
        from fastapi.testclient import TestClient

        def _override():
            yield db_session

        app.dependency_overrides[get_db] = _override
        with TestClient(app) as anon:
            resp = anon.get("/api/org/export")
        app.dependency_overrides.clear()
        assert resp.status_code == 401

    def test_export_cross_tenant_isolation(self, client, onboarded_org, second_org_client):
        """Org B sieht KEINE Daten von Org A."""
        # Org A lädt Dokument hoch
        _upload(client, title="Nur-fuer-Org-A")

        # Org B exportiert
        resp = second_org_client.get("/api/org/export")
        assert resp.status_code == 200

        body = resp.json()
        # Org A's Dokument darf NICHT in Org B's Export auftauchen
        titles = [d["title"] for d in body["documents"]]
        assert "Nur-fuer-Org-A" not in titles

        # Org B's Mitglieder-Email darf nicht Org A's Inhaber enthalten
        emails = [m["email"] for m in body["members"]]
        assert "inhaber@muster.de" not in emails

    def test_export_org_id_filtered(self, client, onboarded_org, second_org_client):
        """org_id im Export entspricht der eigenen Org."""
        resp_a = client.get("/api/org/export")
        resp_b = second_org_client.get("/api/org/export")

        assert resp_a.status_code == 200
        assert resp_b.status_code == 200

        org_a_id = resp_a.json()["org_id"]
        org_b_id = resp_b.json()["org_id"]
        assert org_a_id != org_b_id

        # Alle Mitglieder gehören zur jeweiligen Org
        for m in resp_a.json()["members"]:
            assert m["org_id"] == org_a_id
        for m in resp_b.json()["members"]:
            assert m["org_id"] == org_b_id


# ─── 2) ORG-LÖSCHUNG (Art. 17 / §84 SGB X) ──────────────────────────────────


class TestOrgDelete:
    """POST /api/org/delete"""

    def test_wrong_confirmation_400(self, client, onboarded_org):
        resp = client.post("/api/org/delete", json={"confirmation": "LOESCHEN"})
        assert resp.status_code == 400, resp.text

    def test_empty_confirmation_400(self, client, onboarded_org):
        resp = client.post("/api/org/delete", json={"confirmation": ""})
        assert resp.status_code == 400, resp.text

    def test_almost_confirmation_400(self, client, onboarded_org):
        resp = client.post("/api/org/delete", json={"confirmation": "löschen"})
        assert resp.status_code == 400, resp.text

    def test_pflegekraft_forbidden(self, client, onboarded_org):
        _invite_member(client, email="pflege_del@muster.de", role="pflegekraft")
        _login_as(client, "pflege_del@muster.de")

        resp = client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})
        assert resp.status_code == 403, resp.text

    def test_qmb_forbidden(self, client, onboarded_org):
        _invite_member(client, email="qmb_del@muster.de", role="qmb")
        _login_as(client, "qmb_del@muster.de")

        resp = client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})
        assert resp.status_code == 403, resp.text

    def test_delete_requires_auth(self, db_session):
        """Ohne Auth → 401."""
        from app.main import app
        from app.db.session import get_db
        from fastapi.testclient import TestClient

        def _override():
            yield db_session

        app.dependency_overrides[get_db] = _override
        with TestClient(app) as anon:
            resp = anon.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})
        app.dependency_overrides.clear()
        assert resp.status_code == 401

    def test_correct_confirmation_succeeds(self, client, onboarded_org):
        resp = client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})
        assert resp.status_code == 204, resp.text

    def test_login_fails_after_delete(self, client, onboarded_org):
        """Nach Löschung soll Login des Inhabers fehlschlagen."""
        client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})

        # Logout
        client.post("/auth/logout")

        # Login-Versuch
        login_resp = client.post(
            "/auth/login",
            json={"email": "inhaber@muster.de", "password": "verysecret123"},
        )
        # User ist deaktiviert → Login schlägt fehl
        assert login_resp.status_code in (401, 403), login_resp.text

    def test_document_file_physically_deleted(self, client, onboarded_org, db_session, tmp_path, monkeypatch):
        """Die Datei auf der Platte wird physisch entfernt."""
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        # Temp-Verzeichnis als Storage nutzen
        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        # Encryption deaktivieren für diesen Test
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", "")

        # Dokument hochladen
        content = b"Physisch zu loeschendes Dokument"
        up = _upload(client, data=content)
        assert up.status_code == 201, up.text
        doc_id = up.json()["id"]

        # storage_key direkt aus der DB holen (nicht mehr im Export enthalten)
        from app.models.document import Document as DocModel
        db_doc = db_session.get(DocModel, doc_id)
        assert db_doc is not None, "Dokument muss in der DB sein"
        storage_key = db_doc.storage_key

        # Pfad berechnen
        base = tmp_path
        file_path = base / storage_key
        assert file_path.exists(), f"Datei sollte existieren: {file_path}"

        # Org löschen
        resp = client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})
        assert resp.status_code == 204, resp.text

        # Datei muss weg sein
        assert not file_path.exists(), f"Datei sollte gelöscht sein: {file_path}"

    def test_org_is_inactive_after_delete(self, client, onboarded_org, db_session):
        """Organisation hat is_active=False und deleted_at gesetzt."""
        from app.models.organization import Organization

        # Org-ID ermitteln
        export = client.get("/api/org/export").json()
        org_id = export["org_id"]

        client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})

        org = db_session.get(Organization, org_id)
        assert org is not None
        assert org.is_active is False
        assert org.deleted_at is not None

    def test_users_anonymized_after_delete(self, client, onboarded_org, db_session):
        """User-Daten werden anonymisiert."""
        from app.models.user import User

        export = client.get("/api/org/export").json()
        org_id = export["org_id"]

        client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})

        users = db_session.query(User).filter(User.org_id == org_id).all()
        assert len(users) >= 1
        for u in users:
            assert u.is_active is False
            assert "@invalid" in u.email
            assert u.first_name == "Gelöscht"
            assert u.last_name == "Gelöscht"
            assert u.password_hash == "PURGED"

    def test_events_deleted_after_purge(self, client, onboarded_org, db_session):
        """Events der Org sind nach Purge gelöscht."""
        from app.models.event import Event

        # Event anlegen
        ev = client.post(
            "/api/events",
            json={
                "event_type": "sturz",
                "severity": "niedrig",
                "occurred_at": "2026-01-01T09:00:00",
                "title": "Zu loeschendes Event",
                "description": "Test",
            },
        )
        assert ev.status_code == 201, ev.text

        export = client.get("/api/org/export").json()
        org_id = export["org_id"]

        client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})

        events = db_session.query(Event).filter(Event.org_id == org_id).all()
        assert len(events) == 0, "Events sollten nach Purge gelöscht sein"

    def test_current_api_calls_fail_after_delete(self, client, onboarded_org):
        """Nach Löschung: weitere API-Calls mit altem Token schlagen fehl."""
        client.post("/api/org/delete", json={"confirmation": "LÖSCHEN"})

        # Org-Daten abrufen — User ist inaktiv, Token wird abgelehnt
        resp = client.get("/api/org")
        assert resp.status_code in (401, 403), resp.text


# ─── 3) VERSCHLÜSSELUNG AT-REST (Art. 32 DSGVO) ─────────────────────────────


class TestStorageEncryption:
    """document_storage: Fernet-Verschlüsselung at-rest."""

    @pytest.fixture()
    def fernet_key(self) -> str:
        """Erzeugt einen gültigen Fernet-Key für Tests."""
        from cryptography.fernet import Fernet
        return Fernet.generate_key().decode()

    def test_encrypted_file_is_not_plaintext(self, tmp_path, fernet_key, monkeypatch):
        """Mit gesetztem Key sind die gespeicherten Bytes verschlüsselt."""
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", fernet_key)

        content = b"Sehr sensibler Inhalt der nicht im Klartext liegen darf"
        storage_key, sha256_val, size = storage_mod.save(1, "test.pdf", content)

        # Rohbytes aus Datei lesen
        base = tmp_path
        file_path = base / storage_key
        raw_on_disk = file_path.read_bytes()

        # Auf der Platte darf der Klartext NICHT stehen
        assert content not in raw_on_disk, "Klartext darf nicht auf der Platte liegen!"
        assert raw_on_disk != content

    def test_encrypted_download_returns_plaintext(self, tmp_path, fernet_key, monkeypatch):
        """Download liefert trotz Verschlüsselung den Original-Klartext."""
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", fernet_key)

        content = b"Original-Inhalt zum Testen"
        storage_key, _, _ = storage_mod.save(1, "test.pdf", content)

        stream = storage_mod.open_stream(storage_key)
        result = stream.read()
        assert result == content

    def test_sha256_is_over_plaintext(self, tmp_path, fernet_key, monkeypatch):
        """sha256 wird über Klartext-Bytes berechnet (Integrität stabil)."""
        import hashlib
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", fernet_key)

        content = b"Integrity check content"
        _, sha256_val, size = storage_mod.save(1, "test.pdf", content)

        expected_sha = hashlib.sha256(content).hexdigest()
        assert sha256_val == expected_sha
        assert size == len(content)

    def test_plaintext_without_key(self, tmp_path, monkeypatch):
        """Ohne Key: Datei liegt im Klartext (Abwärtskompatibilität)."""
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", "")

        content = b"Klartext-Inhalt"
        storage_key, _, _ = storage_mod.save(1, "plain.pdf", content)

        base = tmp_path
        file_path = base / storage_key
        raw_on_disk = file_path.read_bytes()

        # Ohne Key: Klartext auf der Platte
        assert raw_on_disk == content

    def test_open_stream_plaintext_without_key(self, tmp_path, monkeypatch):
        """Ohne Key: open_stream liefert Klartext direkt."""
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", "")

        content = b"Direkter Stream ohne Verschluesselung"
        storage_key, _, _ = storage_mod.save(1, "stream.pdf", content)

        stream = storage_mod.open_stream(storage_key)
        result = stream.read()
        assert result == content

    def test_upload_download_via_api_with_encryption(
        self, client, onboarded_org, db_session, tmp_path, fernet_key, monkeypatch
    ):
        """Ende-zu-Ende: Upload + Download via API funktioniert mit Verschlüsselung."""
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", fernet_key)

        content = b"API-Upload mit Fernet-Verschluesselung"
        up = _upload(client, data=content, title="Encrypted Upload",
                     filename="encrypted.txt", content_type="text/plain")
        assert up.status_code == 201, up.text

        doc = up.json()
        doc_id = doc["id"]

        # storage_key direkt aus der DB holen (nicht mehr im Export enthalten)
        from app.models.document import Document as DocModel
        db_session.expire_all()
        db_doc = db_session.get(DocModel, doc_id)
        assert db_doc is not None, "Dokument muss in der DB sein"
        storage_key = db_doc.storage_key

        # Auf Platte ist es verschlüsselt
        file_path = tmp_path / storage_key
        assert file_path.exists()
        raw_on_disk = file_path.read_bytes()
        assert raw_on_disk != content, "API-Upload: Klartext darf nicht auf Platte liegen!"

        # Download liefert Klartext
        dl = client.get(f"/api/documents/{doc_id}/download")
        assert dl.status_code == 200, dl.text
        assert dl.content == content

    def test_sha256_stored_is_plaintext_hash_via_api(
        self, client, onboarded_org, tmp_path, fernet_key, monkeypatch
    ):
        """sha256 in der DB entspricht dem Klartext-Hash, nicht dem verschlüsselten."""
        import hashlib
        import app.services.document_storage as storage_mod
        import app.core.settings as settings_mod

        monkeypatch.setattr(settings_mod.settings, "storage_dir", str(tmp_path))
        monkeypatch.setattr(settings_mod.settings, "storage_encryption_key", fernet_key)

        content = b"Sha256 muss ueber Klartext berechnet sein"
        up = _upload(client, data=content, title="SHA-Test",
                     filename="sha.txt", content_type="text/plain")
        assert up.status_code == 201, up.text

        stored_sha = up.json()["sha256"]
        expected_sha = hashlib.sha256(content).hexdigest()
        assert stored_sha == expected_sha
