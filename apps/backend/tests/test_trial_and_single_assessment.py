"""Tests für Feature A (7-Tage-Trial) und Feature B (nur ein aktiver Assessment).

Feature A:
  - onboard → GET /api/org zeigt trial_active=True, trial_days_left≈7
  - Trial abgelaufen → Schreib-Endpunkte liefern 402
  - GET /api/documents (read) bleibt 200 bei abgelaufenem Trial
  - GET /api/org/export bleibt erreichbar
  - Bezahlter Tarif → trotz abgelaufenem Trial kein 402

Feature B:
  - zweimal POST /assessments → selbe id (idempotent)
  - nach complete → neuer möglich (201)
  - GET /api/readiness/active → aktives Assessment oder 404
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta

import pytest

from seed.seed_checklists import seed_from_files


# ─── Hilfsfixtures ────────────────────────────────────────────────────────────


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    """Client + Org A (pilot-Tier) + Katalog geseedet."""
    seed_from_files(db_session)
    return client


def _expire_trial(db_session, org_id: int) -> None:
    """Setzt trial_ends_at in die Vergangenheit (→ Trial abgelaufen)."""
    from app.models.organization import Organization

    org = db_session.get(Organization, org_id)
    org.trial_ends_at = datetime.utcnow() - timedelta(days=1)
    db_session.commit()


def _set_subscription_tier(db_session, org_id: int, tier: str) -> None:
    """Ändert den subscription_tier direkt in der DB."""
    from app.models.organization import Organization

    org = db_session.get(Organization, org_id)
    org.subscription_tier = tier
    db_session.commit()


def _get_org_id(client) -> int:
    resp = client.get("/api/org")
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


def _make_pdf() -> bytes:
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"


def _upload_doc(client):
    return client.post(
        "/api/documents",
        files={"file": ("test.pdf", io.BytesIO(_make_pdf()), "application/pdf")},
        data={"title": "Test", "doc_type": "sonstiges"},
    )


# ─── Feature A: Trial-Felder in OrgResponse ───────────────────────────────────


class TestTrialOrgResponse:
    def test_trial_active_after_onboard(self, client, onboarded_org):
        """Frisch ongeboardete Org hat trial_active=True und trial_days_left≈7."""
        resp = client.get("/api/org")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["trial_active"] is True
        assert body["trial_days_left"] >= 6  # 7 Tage minus Epsilon für Testlaufzeit

    def test_trial_ends_at_set(self, client, onboarded_org):
        """trial_ends_at ist gesetzt und ca. 14 Tage in der Zukunft (Pricing Phase 5)."""
        resp = client.get("/api/org")
        body = resp.json()
        assert body["trial_ends_at"] is not None
        # Der Server liefert naive UTC-Datetimes; Vergleich ebenfalls naive
        ends = datetime.fromisoformat(body["trial_ends_at"])
        now = datetime.utcnow()
        diff = (ends - now).total_seconds()
        assert diff > 0, "trial_ends_at muss in der Zukunft liegen"
        assert diff < 15 * 86400, "trial_ends_at sollte maximal ~15 Tage entfernt sein"

    def test_trial_inactive_after_expiry(self, client, db_session, onboarded_org):
        """Nach Ablauf des Trials: trial_active=False, trial_days_left=0."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)

        resp = client.get("/api/org")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["trial_active"] is False
        assert body["trial_days_left"] == 0

    def test_paid_tier_always_active(self, client, db_session, onboarded_org):
        """Bezahlter Tarif → trial_active=True unabhängig vom trial_ends_at."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)
        _set_subscription_tier(db_session, org_id, "paid")

        resp = client.get("/api/org")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["trial_active"] is True


# ─── Feature A: Enforcement (402 bei abgelaufenem Trial) ─────────────────────


class TestTrialEnforcement:
    def test_write_document_upload_blocked_after_trial(self, client, db_session, onboarded_org):
        """POST /api/documents → 402 wenn Trial abgelaufen."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)

        resp = _upload_doc(client)
        assert resp.status_code == 402, resp.text

    def test_read_documents_still_works_after_trial(self, client, db_session, onboarded_org):
        """GET /api/documents bleibt 200 auch nach Trial-Ablauf."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)

        resp = client.get("/api/documents")
        assert resp.status_code == 200, resp.text

    def test_get_org_export_still_works_after_trial(self, client, db_session, onboarded_org):
        """GET /api/org/export bleibt auch nach Trial-Ablauf erreichbar."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)

        resp = client.get("/api/org/export")
        assert resp.status_code == 200, resp.text

    def test_write_readiness_blocked_after_trial(self, seeded_client, db_session):
        """POST /api/readiness/assessments → 402 wenn Trial abgelaufen."""
        org_id = _get_org_id(seeded_client)
        _expire_trial(db_session, org_id)

        resp = seeded_client.post("/api/readiness/assessments", json={})
        assert resp.status_code == 402, resp.text

    def test_paid_tier_allows_write_after_trial_expiry(self, client, db_session, onboarded_org):
        """Bezahlter Tarif → auch nach Trial-Ablauf kein 402 auf Schreibzugriff."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)
        _set_subscription_tier(db_session, org_id, "paid")

        resp = _upload_doc(client)
        # Sollte 201 (erstellt) sein — kein 402
        assert resp.status_code == 201, resp.text

    def test_trial_active_allows_write(self, client, onboarded_org):
        """Aktiver Trial → Schreiben weiterhin erlaubt (kein 402)."""
        resp = _upload_doc(client)
        assert resp.status_code == 201, resp.text

    def test_trial_blocked_message(self, client, db_session, onboarded_org):
        """402-Response enthält die korrekte Fehlermeldung."""
        org_id = _get_org_id(client)
        _expire_trial(db_session, org_id)

        resp = _upload_doc(client)
        assert resp.status_code == 402
        body = resp.json()
        assert "Demo-Zeitraum" in body["detail"]


# ─── Feature B: Nur EIN aktiver Readiness-Check ──────────────────────────────


class TestSingleActiveAssessment:
    def test_double_post_returns_same_assessment(self, seeded_client):
        """Zweimal POST /assessments → selbe Assessment-ID (idempotent)."""
        r1 = seeded_client.post("/api/readiness/assessments", json={})
        assert r1.status_code == 201, r1.text
        id1 = r1.json()["id"]

        r2 = seeded_client.post("/api/readiness/assessments", json={})
        assert r2.status_code == 200, r2.text
        id2 = r2.json()["id"]

        assert id1 == id2, "Zweiter Aufruf muss dasselbe Assessment zurückgeben"

    def test_no_duplicate_assessments_in_list(self, seeded_client):
        """Nach zwei POST-Aufrufen gibt es nur ein in_progress-Assessment."""
        seeded_client.post("/api/readiness/assessments", json={})
        seeded_client.post("/api/readiness/assessments", json={})

        resp = seeded_client.get("/api/readiness/assessments")
        assert resp.status_code == 200, resp.text
        assessments = resp.json()
        in_progress = [a for a in assessments if a["status"] == "in_progress"]
        assert len(in_progress) == 1, "Es darf nur ein in_progress-Assessment geben"

    def test_new_assessment_possible_after_complete(self, seeded_client):
        """Nach complete eines Assessments kann ein neues erstellt werden."""
        r1 = seeded_client.post("/api/readiness/assessments", json={})
        assert r1.status_code == 201, r1.text
        assessment_id = r1.json()["id"]

        # Assessment abschließen
        rc = seeded_client.post(f"/api/readiness/assessments/{assessment_id}/complete")
        assert rc.status_code == 200, rc.text

        # Neues Assessment starten → muss 201 sein
        r2 = seeded_client.post("/api/readiness/assessments", json={})
        assert r2.status_code == 201, r2.text
        assert r2.json()["id"] != assessment_id, "Nach complete muss ein neues Assessment entstehen"

    def test_get_active_assessment_returns_in_progress(self, seeded_client):
        """GET /api/readiness/active → liefert das aktive Assessment."""
        r1 = seeded_client.post("/api/readiness/assessments", json={})
        assert r1.status_code == 201, r1.text
        assessment_id = r1.json()["id"]

        resp = seeded_client.get("/api/readiness/active")
        assert resp.status_code == 200, resp.text
        assert resp.json()["id"] == assessment_id

    def test_get_active_assessment_404_when_none(self, seeded_client):
        """GET /api/readiness/active → 404 wenn kein Assessment in_progress."""
        resp = seeded_client.get("/api/readiness/active")
        assert resp.status_code == 404, resp.text

    def test_get_active_assessment_404_after_complete(self, seeded_client):
        """GET /api/readiness/active → 404 nach complete des einzigen Assessments."""
        r1 = seeded_client.post("/api/readiness/assessments", json={})
        assessment_id = r1.json()["id"]
        seeded_client.post(f"/api/readiness/assessments/{assessment_id}/complete")

        resp = seeded_client.get("/api/readiness/active")
        assert resp.status_code == 404, resp.text
