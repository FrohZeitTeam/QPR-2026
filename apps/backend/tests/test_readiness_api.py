"""API-Tests für Modul 1: QPR-Readiness-Check.

Fixture-Konventionen:
  - client + onboarded_org: Org A (pruefteil=1a), Inhaber eingeloggt.
  - second_org_client: Org B (pruefteil=1b), eigene Cookie-Jar.
  - seeded_client: client mit Katalog-Seed.
"""

from __future__ import annotations

import io

import pytest

from seed.seed_checklists import seed_from_files


# ─── Hilfsfixture: Katalog in In-Memory-DB seedet ────────────────────────────


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    """Client mit geseedeten Katalogdaten + eingeloggtem Inhaber Org A."""
    seed_from_files(db_session)
    return client


@pytest.fixture()
def seeded_second_client(second_org_client, db_session):
    """second_org_client mit geseedeten Katalogdaten (Org B, pruefteil=1b)."""
    # Katalog wird einmal geseedet (idempotent, falls seeded_client ihn schon geseedet hat)
    seed_from_files(db_session)
    return second_org_client


# ─── Catalog ─────────────────────────────────────────────────────────────────


class TestCatalog:
    def test_get_active_catalog(self, seeded_client):
        resp = seeded_client.get("/api/catalog/active")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "version" in body
        assert body["version"]["pruefteil"] == "1a"
        assert body["total_items"] > 40
        assert len(body["aspects"]) > 0

    def test_list_versions(self, seeded_client):
        resp = seeded_client.get("/api/catalog/versions")
        assert resp.status_code == 200, resp.text
        versions = resp.json()
        assert len(versions) >= 1

    def test_active_catalog_requires_auth(self, client, db_session):
        """Ohne Login → 401."""
        seed_from_files(db_session)
        # Neuer Client ohne Cookies
        from fastapi.testclient import TestClient
        from app.main import app
        from app.db.session import get_db

        def _override():
            yield db_session

        app.dependency_overrides[get_db] = _override
        with TestClient(app, cookies={}) as anon:
            resp = anon.get("/api/catalog/active")
        assert resp.status_code == 401
        app.dependency_overrides.clear()


# ─── Assessment anlegen ───────────────────────────────────────────────────────


class TestCreateAssessment:
    def test_create_binds_active_version(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["status"] == "in_progress"
        assert body["version_id"] > 0

    def test_create_with_title(self, seeded_client):
        resp = seeded_client.post(
            "/api/readiness/assessments", json={"title": "Test QPR 2026"}
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["title"] == "Test QPR 2026"

    def test_list_assessments(self, seeded_client):
        seeded_client.post("/api/readiness/assessments", json={})
        resp = seeded_client.get("/api/readiness/assessments")
        assert resp.status_code == 200, resp.text
        assert len(resp.json()) >= 1


# ─── Antworten (upsert) ───────────────────────────────────────────────────────


class TestAnswers:
    def _create_assessment(self, client):
        resp = client.post("/api/readiness/assessments", json={"title": "Test"})
        assert resp.status_code == 201
        return resp.json()

    def _get_first_item_id(self, client):
        """Holt die erste Item-ID aus dem aktiven Katalog."""
        resp = client.get("/api/catalog/active")
        assert resp.status_code == 200
        aspects = resp.json()["aspects"]
        return aspects[0]["items"][0]["id"]

    def test_upsert_answer_creates(self, seeded_client):
        assessment = self._create_assessment(seeded_client)
        item_id = self._get_first_item_id(seeded_client)

        resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
            json={"status": "erfuellt", "note": "Alles in Ordnung"},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["status"] == "erfuellt"
        assert body["note"] == "Alles in Ordnung"
        assert body["item_id"] == item_id

    def test_upsert_answer_updates(self, seeded_client):
        assessment = self._create_assessment(seeded_client)
        item_id = self._get_first_item_id(seeded_client)

        seeded_client.put(
            f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
            json={"status": "erfuellt"},
        )
        resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
            json={"status": "teilweise", "note": "Verbesserungsbedarf"},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "teilweise"

    def test_upsert_invalid_status(self, seeded_client):
        assessment = self._create_assessment(seeded_client)
        item_id = self._get_first_item_id(seeded_client)
        resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
            json={"status": "ungueltig"},
        )
        assert resp.status_code == 422


# ─── Detail mit Ampeln ────────────────────────────────────────────────────────


class TestAssessmentDetail:
    def test_detail_includes_scores_and_ampeln(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assert resp.status_code == 201
        assessment_id = resp.json()["id"]

        # Katalog holen für Item-IDs
        catalog_resp = seeded_client.get("/api/catalog/active")
        items = catalog_resp.json()["aspects"][0]["items"]
        item_id = items[0]["id"]

        # Eine Antwort setzen
        seeded_client.put(
            f"/api/readiness/assessments/{assessment_id}/answers/{item_id}",
            json={"status": "erfuellt"},
        )

        resp = seeded_client.get(f"/api/readiness/assessments/{assessment_id}")
        assert resp.status_code == 200, resp.text
        body = resp.json()

        assert "overall_score" in body
        assert "overall_ampel" in body
        assert "qb_scores" in body
        assert "answers" in body
        assert len(body["answers"]) == 1
        # QB-Scores müssen Ampel-Felder haben
        for qb_key, qb_data in body["qb_scores"].items():
            assert "ampel" in qb_data
            assert "score" in qb_data

    def test_detail_foreign_assessment_404(self, seeded_client, seeded_second_client):
        """Assessment einer anderen Org → 404."""
        resp = seeded_second_client.post("/api/readiness/assessments", json={})
        assert resp.status_code == 201
        foreign_id = resp.json()["id"]

        resp = seeded_client.get(f"/api/readiness/assessments/{foreign_id}")
        assert resp.status_code == 404


# ─── Lückenliste ─────────────────────────────────────────────────────────────


class TestGaps:
    def test_gaps_contains_unanswered_items(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]

        # Noch keine Antworten → alle Items sind Lücken
        resp = seeded_client.get(f"/api/readiness/assessments/{assessment_id}/gaps")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["total_gaps"] > 0
        assert "gaps_by_qb" in body

    def test_gaps_no_erfuellt_in_gaps(self, seeded_client):
        """Erfüllte Items tauchen NICHT in der Lückenliste auf."""
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]

        catalog_resp = seeded_client.get("/api/catalog/active")
        item_id = catalog_resp.json()["aspects"][0]["items"][0]["id"]

        seeded_client.put(
            f"/api/readiness/assessments/{assessment_id}/answers/{item_id}",
            json={"status": "erfuellt"},
        )

        resp = seeded_client.get(f"/api/readiness/assessments/{assessment_id}/gaps")
        body = resp.json()
        # Kein Gap-Eintrag darf item_id (erfuellt) enthalten
        all_gap_ids = [
            g["item_id"]
            for gaps in body["gaps_by_qb"].values()
            for g in gaps
        ]
        assert item_id not in all_gap_ids


# ─── Complete ─────────────────────────────────────────────────────────────────


class TestComplete:
    def test_complete_sets_completed_at_and_status(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]

        resp = seeded_client.post(
            f"/api/readiness/assessments/{assessment_id}/complete"
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["status"] == "completed"
        assert body["completed_at"] is not None

    def test_complete_twice_is_422(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]
        seeded_client.post(f"/api/readiness/assessments/{assessment_id}/complete")
        resp = seeded_client.post(
            f"/api/readiness/assessments/{assessment_id}/complete"
        )
        assert resp.status_code == 422


# ─── PDF-Report ──────────────────────────────────────────────────────────────


class TestPdfReport:
    def test_report_pdf_starts_with_pdf_header(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={"title": "PDF-Test"})
        assessment_id = resp.json()["id"]

        resp = seeded_client.get(
            f"/api/readiness/assessments/{assessment_id}/report.pdf"
        )
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content[:4] == b"%PDF"


# ─── Evidence ────────────────────────────────────────────────────────────────


class TestEvidence:
    def _upload_doc(self, client):
        data = b"%PDF-1.4\n%%EOF"
        return client.post(
            "/api/documents",
            files={"file": ("test.pdf", io.BytesIO(data), "application/pdf")},
            data={"title": "Evidence-Dok", "doc_type": "sonstiges"},
        )

    def test_add_evidence_own_document(self, seeded_client):
        # Assessment + Antwort anlegen
        assessment_resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = assessment_resp.json()["id"]

        catalog_resp = seeded_client.get("/api/catalog/active")
        item_id = catalog_resp.json()["aspects"][0]["items"][0]["id"]

        answer_resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment_id}/answers/{item_id}",
            json={"status": "teilweise"},
        )
        answer_id = answer_resp.json()["id"]

        # Dokument hochladen
        doc_resp = self._upload_doc(seeded_client)
        assert doc_resp.status_code == 201, doc_resp.text
        doc_id = doc_resp.json()["id"]

        # Evidence verknüpfen
        resp = seeded_client.post(
            f"/api/readiness/assessments/{assessment_id}/answers/{answer_id}/evidence",
            json={"document_id": doc_id},
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["document_id"] == doc_id

    def test_add_evidence_foreign_document_404(
        self, seeded_client, seeded_second_client
    ):
        """Dokument einer anderen Org → 404."""
        # Dokument in Org B hochladen
        doc_resp = self._upload_doc(seeded_second_client)
        assert doc_resp.status_code == 201
        foreign_doc_id = doc_resp.json()["id"]

        # Assessment in Org A
        assessment_resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = assessment_resp.json()["id"]

        catalog_resp = seeded_client.get("/api/catalog/active")
        item_id = catalog_resp.json()["aspects"][0]["items"][0]["id"]

        answer_resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment_id}/answers/{item_id}",
            json={"status": "teilweise"},
        )
        answer_id = answer_resp.json()["id"]

        # Fremdes Dokument → 404
        resp = seeded_client.post(
            f"/api/readiness/assessments/{assessment_id}/answers/{answer_id}/evidence",
            json={"document_id": foreign_doc_id},
        )
        assert resp.status_code == 404


# ─── Tenant-Isolation ────────────────────────────────────────────────────────


class TestTenantIsolation:
    def test_foreign_assessment_404(self, seeded_client, seeded_second_client):
        """Assessment von Org B ist für Org A unsichtbar."""
        resp = seeded_second_client.post("/api/readiness/assessments", json={})
        assert resp.status_code == 201
        foreign_id = resp.json()["id"]

        # Org A sieht es nicht
        resp = seeded_client.get(f"/api/readiness/assessments/{foreign_id}")
        assert resp.status_code == 404

    def test_list_assessments_only_own(self, seeded_client, seeded_second_client):
        """List zeigt nur eigene Assessments."""
        seeded_client.post("/api/readiness/assessments", json={"title": "OrgA"})
        seeded_second_client.post("/api/readiness/assessments", json={"title": "OrgB"})

        resp = seeded_client.get("/api/readiness/assessments")
        assessments = resp.json()
        titles = [a["title"] for a in assessments]
        assert "OrgA" in titles
        assert "OrgB" not in titles

    def test_gaps_foreign_assessment_404(self, seeded_client, seeded_second_client):
        resp = seeded_second_client.post("/api/readiness/assessments", json={})
        foreign_id = resp.json()["id"]

        resp = seeded_client.get(f"/api/readiness/assessments/{foreign_id}/gaps")
        assert resp.status_code == 404
