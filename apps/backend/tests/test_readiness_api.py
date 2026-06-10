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

    def _find_item_by_auftragsabhaengig(self, client, want: bool):
        """(item_id, bewertungstyp) eines Items unter einem Aspekt mit
        auftragsabhaengig==want; None falls keiner existiert."""
        aspects = client.get("/api/catalog/active").json()["aspects"]
        for a in aspects:
            if bool(a.get("auftragsabhaengig")) == want and a["items"]:
                return a["items"][0]["id"], a.get("bewertungstyp", "ABCD")
        return None

    def test_nz_rejected_for_non_auftragsabhaengig(self, seeded_client):
        """nz-Gate (#3): „entfällt" auf einem pflichtigen (nicht auftragsabh.)
        Prüfpunkt wird serverseitig mit 422 abgelehnt."""
        assessment = self._create_assessment(seeded_client)
        found = self._find_item_by_auftragsabhaengig(seeded_client, want=False)
        assert found is not None, "kein nicht-auftragsabhängiger Aspekt im Seed"
        item_id, _ = found
        resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
            json={"status": "entfaellt"},
        )
        assert resp.status_code == 422, resp.text
        assert "auftragsabhäng" in resp.json()["detail"].lower()

    def test_nz_allowed_for_auftragsabhaengig(self, seeded_client):
        """Bei auftragsabhängigen Prüfpunkten bleibt „entfällt/tnz" zulässig."""
        assessment = self._create_assessment(seeded_client)
        found = self._find_item_by_auftragsabhaengig(seeded_client, want=True)
        if found is None:
            import pytest
            pytest.skip("kein auftragsabhängiger Aspekt im aktiven Seed")
        item_id, typ = found
        status = "tnz" if typ == "binaer" else "entfaellt"
        resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
            json={"status": status},
        )
        assert resp.status_code == 200, resp.text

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

    def test_gaps_excludes_freitext_qb4(self, seeded_client):
        """Freitext-Items (QB4/1a) sind kein Bewertungsbereich → nie eine Lücke,
        auch wenn unbeantwortet (behebt R3/R5/R9-Befund build_gaps freitext)."""
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]
        # Ohne jede Antwort dürfen freitext-Bereiche NICHT als Lücke erscheinen.
        gaps = seeded_client.get(
            f"/api/readiness/assessments/{assessment_id}/gaps"
        ).json()
        assert "QB4" not in gaps["gaps_by_qb"], "QB4 (freitext) fälschlich als Lücke gelistet"

    def test_gaps_auftragsabhaengig_unbeantwortet_keine_luecke(
        self, seeded_client, db_session
    ):
        """F2 (UI/UX-Plan): unbeantwortete Punkte auftragsabhängiger Aspekte
        zählen nicht als Lücke — sie warten auf die Zuordnung (anbieten ja/nein)
        und werden separat als auftragsabhaengig_offen gemeldet. Eine aktive
        C-Bewertung zählt dagegen voll."""
        from app.models.checklist import ChecklistAspect

        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]

        # Einen ABCD-Aspekt des AKTIVEN Katalogs (Version des Assessments!)
        # als auftragsabhängig markieren — nicht irgendeinen aus einer
        # anderen Seed-Version.
        catalog = seeded_client.get("/api/catalog/active").json()
        ziel = next(
            a for a in catalog["aspects"]
            if a.get("bewertungstyp", "ABCD") == "ABCD" and a["items"]
        )
        aspect = db_session.get(ChecklistAspect, ziel["id"])
        assert aspect is not None
        aspect.auftragsabhaengig = True
        db_session.commit()

        gaps = seeded_client.get(
            f"/api/readiness/assessments/{assessment_id}/gaps"
        ).json()
        offene_ids = [
            g["item_id"] for lst in gaps["gaps_by_qb"].values() for g in lst
        ]
        item_ids = [i.id for i in aspect.items]
        assert not set(item_ids) & set(offene_ids), (
            "Unbeantwortete auftragsabhängige Punkte dürfen keine Lücke sein"
        )
        assert gaps["auftragsabhaengig_offen"] >= len(item_ids)

        # Aktive C-Bewertung macht den Punkt wieder zur echten Lücke.
        seeded_client.put(
            f"/api/readiness/assessments/{assessment_id}/answers/{item_ids[0]}",
            json={"status": "C"},
        )
        gaps2 = seeded_client.get(
            f"/api/readiness/assessments/{assessment_id}/gaps"
        ).json()
        offene_ids2 = [
            g["item_id"] for lst in gaps2["gaps_by_qb"].values() for g in lst
        ]
        assert item_ids[0] in offene_ids2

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

    def test_gaps_answered_item_has_answer_id(self, seeded_client):
        """Beantwortetes Lücken-Item (Status 'offen') enthält die korrekte answer_id."""
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]

        catalog_resp = seeded_client.get("/api/catalog/active")
        item_id = catalog_resp.json()["aspects"][0]["items"][0]["id"]

        # Item mit Status "offen" beantworten — bleibt eine Lücke, hat aber eine answer_id
        answer_resp = seeded_client.put(
            f"/api/readiness/assessments/{assessment_id}/answers/{item_id}",
            json={"status": "offen"},
        )
        assert answer_resp.status_code == 200, answer_resp.text
        expected_answer_id = answer_resp.json()["id"]

        gaps_resp = seeded_client.get(f"/api/readiness/assessments/{assessment_id}/gaps")
        assert gaps_resp.status_code == 200, gaps_resp.text
        body = gaps_resp.json()

        all_gaps = [
            g
            for gaps in body["gaps_by_qb"].values()
            for g in gaps
        ]
        matching = [g for g in all_gaps if g["item_id"] == item_id]
        assert len(matching) == 1, "Das beantwortete Item muss genau einmal in den Gaps erscheinen"
        assert matching[0]["answer_id"] == expected_answer_id

    def test_gaps_unanswered_item_has_null_answer_id(self, seeded_client):
        """Unbeantwortetes Lücken-Item hat answer_id == null."""
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = resp.json()["id"]

        gaps_resp = seeded_client.get(f"/api/readiness/assessments/{assessment_id}/gaps")
        assert gaps_resp.status_code == 200, gaps_resp.text
        body = gaps_resp.json()

        all_gaps = [
            g
            for gaps in body["gaps_by_qb"].values()
            for g in gaps
        ]
        assert len(all_gaps) > 0, "Leeres Assessment muss Lücken haben"
        # Alle Items sind unbeantwortet → answer_id muss None sein
        for gap in all_gaps:
            assert gap["answer_id"] is None, (
                f"Item {gap['item_id']} hat keine Antwort, answer_id muss None sein, "
                f"ist aber {gap['answer_id']!r}"
            )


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


class TestGapsCsv:
    def test_gaps_csv_export(self, seeded_client):
        a = seeded_client.post("/api/readiness/assessments", json={}).json()["id"]
        # ein paar ABCD-Items mit C beantworten → echte Lücke
        cat = seeded_client.get("/api/catalog/active").json()
        for asp in cat["aspects"]:
            if asp.get("bewertungstyp") == "ABCD":
                for it in asp["items"][:2]:
                    seeded_client.put(
                        f"/api/readiness/assessments/{a}/answers/{it['id']}",
                        json={"status": "C"},
                    )
                break
        resp = seeded_client.get(f"/api/readiness/assessments/{a}/gaps.csv")
        assert resp.status_code == 200, resp.text
        assert "text/csv" in resp.headers["content-type"]
        assert "attachment" in resp.headers.get("content-disposition", "")
        body = resp.content.decode("utf-8-sig")  # BOM tolerieren
        assert "Prüfpunkt" in body and "Frage" in body  # Header
        assert "QB1" in body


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


# ─── #40 PATCH /assessments – Umbenennung ─────────────────────────────────────


class TestPatchAssessment:
    def test_patch_title(self, seeded_client):
        """PATCH /assessments/{ref} benennt das Assessment um (#40)."""
        resp = seeded_client.post("/api/readiness/assessments", json={"title": "Ursprung"})
        assert resp.status_code == 201
        ref = resp.json()["public_token"]

        patch = seeded_client.patch(
            f"/api/readiness/assessments/{ref}",
            json={"title": "Umbenannt QPR 2026"},
        )
        assert patch.status_code == 200, patch.text
        assert patch.json()["title"] == "Umbenannt QPR 2026"

    def test_patch_completed_422(self, seeded_client):
        """Abgeschlossenes Assessment kann nicht umbenannt werden (422)."""
        aid = seeded_client.post("/api/readiness/assessments", json={}).json()["id"]
        seeded_client.post(f"/api/readiness/assessments/{aid}/complete")
        resp = seeded_client.patch(
            f"/api/readiness/assessments/{aid}",
            json={"title": "Versuch"},
        )
        assert resp.status_code == 422

    def test_patch_foreign_404(self, seeded_client, seeded_second_client):
        """Fremdes Assessment → 404 (Tenant-Isolation) (#40)."""
        foreign_id = seeded_second_client.post(
            "/api/readiness/assessments", json={}
        ).json()["id"]
        resp = seeded_client.patch(
            f"/api/readiness/assessments/{foreign_id}",
            json={"title": "Angriff"},
        )
        assert resp.status_code == 404


# ─── #71 overall_ampel_reason in AssessmentDetail ─────────────────────────────


class TestOverallAmpelReason:
    def test_reason_present_in_detail(self, seeded_client):
        """GET /assessments/{ref} liefert overall_ampel_reason (#71)."""
        aid = seeded_client.post("/api/readiness/assessments", json={}).json()["id"]
        # C-Antwort setzen → rot
        item_id = seeded_client.get("/api/catalog/active").json()["aspects"][0]["items"][0]["id"]
        seeded_client.put(
            f"/api/readiness/assessments/{aid}/answers/{item_id}",
            json={"status": "C"},
        )
        resp = seeded_client.get(f"/api/readiness/assessments/{aid}")
        assert resp.status_code == 200
        body = resp.json()
        assert "overall_ampel_reason" in body
        assert isinstance(body["overall_ampel_reason"], str)
        assert body["overall_ampel_reason"]  # nicht leer wenn rot


# ─── #38 negative_folgen in Gaps korrekt durchgereicht ────────────────────────


class TestNegativeFolgenInGaps:
    def test_negative_folgen_true_appears_in_gaps(self, seeded_client):
        """negative_folgen=True an einer C/D-Antwort erscheint in /gaps (#38)."""
        aid = seeded_client.post("/api/readiness/assessments", json={}).json()["id"]
        item_id = seeded_client.get("/api/catalog/active").json()["aspects"][0]["items"][0]["id"]

        # Antwort mit negative_folgen=True setzen
        seeded_client.put(
            f"/api/readiness/assessments/{aid}/answers/{item_id}",
            json={"status": "C", "negative_folgen": True},
        )
        gaps = seeded_client.get(f"/api/readiness/assessments/{aid}/gaps").json()
        all_gaps = [
            g for gaps_list in gaps["gaps_by_qb"].values() for g in gaps_list
        ]
        matching = [g for g in all_gaps if g["item_id"] == item_id]
        assert len(matching) == 1
        assert matching[0]["negative_folgen"] is True, (
            f"negative_folgen sollte True sein, ist: {matching[0]['negative_folgen']!r}"
        )
