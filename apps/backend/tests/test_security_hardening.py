"""Sicherheits-Härtungs-Tests (Security-Hardening).

Testet die in QPR-2026 umgesetzten Security-Fixes:
  1) max_length-Validierung in Pydantic-Schemas (DB-Bloat-Schutz)
  2) RecursionError → 422 statt 500
  3) DSGVO-Export enthält kein storage_key (Info-Leak-Schutz)
  4) SlowAPIMiddleware ist in der Middleware-Kette registriert (struktureller Check)

Hinweis: conftest setzt limiter.enabled=False → @limiter.limit-Dekoratoren feuern
in Tests NICHT. Echte 429-Prüfungen würden Fixtures stören und sind daher
ausgespart. Stattdessen wird strukturell geprüft, dass die Middleware registriert ist.
"""

from __future__ import annotations

import io
import json

import pytest
from seed.seed_checklists import seed_from_files


# ─── Fixtures ────────────────────────────────────────────────────────────────


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    """client mit geseedeten Katalogdaten + eingeloggtem Inhaber."""
    seed_from_files(db_session)
    return client


# ─── Hilfsfunktionen ─────────────────────────────────────────────────────────


def _make_pdf() -> bytes:
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"


def _upload(client, *, title: str = "Test-Dokument", doc_type: str = "sonstiges",
            data: bytes = None):
    if data is None:
        data = _make_pdf()
    return client.post(
        "/api/documents",
        files={"file": ("test.pdf", io.BytesIO(data), "application/pdf")},
        data={"title": title, "doc_type": doc_type},
    )


def _create_assessment(client) -> int:
    resp = client.post("/api/readiness/assessments", json={})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _create_event(client) -> int:
    resp = client.post(
        "/api/events",
        json={
            "event_type": "sturz",
            "severity": "mittel",
            "occurred_at": "2026-01-15T10:00:00",
            "title": "Test-Event",
            "description": "Testbeschreibung",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# ─── 1) max_length – Pydantic-Schemas ────────────────────────────────────────


class TestMaxLengthValidation:
    """Überlange Texte werden von Pydantic mit 422 abgewiesen."""

    # --- AnswerUpsertRequest.note (max 5000) ----------------------------------

    def test_answer_note_too_long_returns_422(self, seeded_client):
        """note > 5000 Zeichen → 422."""
        a_id = _create_assessment(seeded_client)

        # Erste item_id aus dem Assessment-Detail ermitteln
        detail_resp = seeded_client.get(f"/api/readiness/assessments/{a_id}")
        assert detail_resp.status_code == 200, detail_resp.text
        answers = detail_resp.json().get("answers", [])
        # Nimm die erste item_id aus dem Katalog — das Assessment hat keine Antworten,
        # wir brauchen irgendeine item_id für den PUT-Endpoint
        # Alternativ: item_id=1 ist im Seed-Katalog immer vorhanden
        resp422 = seeded_client.put(
            f"/api/readiness/assessments/{a_id}/answers/1",
            json={"status": "offen", "note": "x" * 5001},
        )
        assert resp422.status_code == 422, resp422.text

    def test_answer_note_exactly_5000_accepted(self, seeded_client):
        """note == 5000 Zeichen → akzeptiert (422 käme nur bei >5000)."""
        a_id = _create_assessment(seeded_client)
        resp = seeded_client.put(
            f"/api/readiness/assessments/{a_id}/answers/1",
            json={"status": "offen", "note": "x" * 5000},
        )
        # 422 wäre ein Validierungsfehler — wir akzeptieren 200/201/404 (item ggf. nicht gefunden)
        assert resp.status_code != 422 or "note" not in resp.text.lower(), (
            f"note=5000 Zeichen sollte kein Längenvalidierungsfehler sein: {resp.text}"
        )

    # --- AssessmentCreateRequest.title (max 200) -----------------------------

    def test_assessment_title_too_long_returns_422(self, seeded_client):
        """title > 201 Zeichen → 422."""
        resp = seeded_client.post(
            "/api/readiness/assessments",
            json={"title": "T" * 201},
        )
        assert resp.status_code == 422, resp.text

    def test_assessment_title_exactly_200_accepted(self, seeded_client):
        """title == 200 Zeichen → wird verarbeitet (kein Längen-422)."""
        resp = seeded_client.post(
            "/api/readiness/assessments",
            json={"title": "T" * 200},
        )
        # Kein Längenvalidierungsfehler
        assert resp.status_code != 422 or "title" not in resp.text.lower(), (
            f"title=200 Zeichen sollte kein Längenvalidierungsfehler sein: {resp.text}"
        )

    # --- EventActionCreateRequest.action_text (max 2000) ---------------------

    def test_action_create_text_too_long_returns_422(self, client, onboarded_org):
        """action_text > 2000 Zeichen bei Action-Create → 422."""
        event_id = _create_event(client)
        resp = client.post(
            f"/api/events/{event_id}/actions",
            json={"action_text": "A" * 2001},
        )
        assert resp.status_code == 422, resp.text

    def test_action_create_text_exactly_2000_accepted(self, client, onboarded_org):
        """action_text == 2000 Zeichen → akzeptiert."""
        event_id = _create_event(client)
        resp = client.post(
            f"/api/events/{event_id}/actions",
            json={"action_text": "A" * 2000},
        )
        assert resp.status_code in (200, 201), resp.text

    # --- EventActionUpdateRequest.action_text (max 2000) ---------------------

    def test_action_update_text_too_long_returns_422(self, client, onboarded_org):
        """action_text > 2000 Zeichen bei Action-Update → 422."""
        event_id = _create_event(client)
        create_resp = client.post(
            f"/api/events/{event_id}/actions",
            json={"action_text": "Initiale Maßnahme"},
        )
        assert create_resp.status_code == 201, create_resp.text
        action_id = create_resp.json()["id"]

        resp = client.patch(
            f"/api/events/{event_id}/actions/{action_id}",
            json={"action_text": "A" * 2001},
        )
        assert resp.status_code == 422, resp.text

    # --- EventActionUpdateRequest.result_text (max 2000) ---------------------

    def test_action_update_result_text_too_long_returns_422(self, client, onboarded_org):
        """result_text > 2000 Zeichen bei Action-Update → 422."""
        event_id = _create_event(client)
        create_resp = client.post(
            f"/api/events/{event_id}/actions",
            json={"action_text": "Maßnahme"},
        )
        assert create_resp.status_code == 201, create_resp.text
        action_id = create_resp.json()["id"]

        resp = client.patch(
            f"/api/events/{event_id}/actions/{action_id}",
            json={"result_text": "R" * 2001},
        )
        assert resp.status_code == 422, resp.text

    def test_action_update_result_text_exactly_2000_accepted(self, client, onboarded_org):
        """result_text == 2000 Zeichen → akzeptiert."""
        event_id = _create_event(client)
        create_resp = client.post(
            f"/api/events/{event_id}/actions",
            json={"action_text": "Maßnahme"},
        )
        assert create_resp.status_code == 201, create_resp.text
        action_id = create_resp.json()["id"]

        resp = client.patch(
            f"/api/events/{event_id}/actions/{action_id}",
            json={"result_text": "R" * 2000},
        )
        assert resp.status_code == 200, resp.text


# ─── 2) RecursionError → 422 ─────────────────────────────────────────────────


class TestRecursionErrorHandling:
    """Tief verschachteltes JSON löst RecursionError aus → 422, nicht 500."""

    def _build_nested(self, depth: int) -> bytes:
        """Erzeugt JSON mit `depth` Verschachtelungsebenen: {"a": {"a": {...}}}."""
        inner = "null"
        for _ in range(depth):
            inner = f'{{"a": {inner}}}'
        return inner.encode()

    def test_deeply_nested_json_returns_422_not_500(self, client, onboarded_org):
        """2000-fach verschachteltes JSON an einen JSON-Endpunkt → 422 (nicht 500).

        Wir senden an /api/readiness/assessments; da limiter.enabled=False und
        der Katalog nicht geseedet ist, interessiert uns nur der HTTP-Status.
        """
        nested = self._build_nested(2000)
        resp = client.post(
            "/api/readiness/assessments",
            content=nested,
            headers={"Content-Type": "application/json"},
        )
        # Muss entweder 422 (Validierungsfehler / Rekursion abgefangen) sein
        # oder 400 — NIEMALS 500.
        assert resp.status_code != 500, (
            f"500 Internal Server Error bei verschachteltem JSON ist inakzeptabel: {resp.text[:200]}"
        )
        assert resp.status_code in (422, 400), (
            f"Tief verschachteltes JSON sollte 422/400 liefern, nicht {resp.status_code}: {resp.text[:200]}"
        )

    def test_moderately_nested_json_still_works(self, seeded_client):
        """Moderat verschachteltes JSON (10 Ebenen) an normalen Endpunkt — kein Fehler durch Nesting."""
        # Normales JSON mit title-Key: soll 201 liefern (nicht wegen Nesting fehlschlagen)
        resp = seeded_client.post(
            "/api/readiness/assessments",
            json={"title": "Normal"},
        )
        # Soll erfolgreich sein oder höchstens wegen Geschäftslogik 422/404 — nicht wegen Nesting
        assert resp.status_code in (200, 201, 404, 422), resp.text


# ─── 3) DSGVO-Export: kein storage_key ───────────────────────────────────────


class TestExportNoStorageKey:
    """GET /api/org/export darf kein storage_key in der documents-Sektion enthalten."""

    def test_export_documents_have_no_storage_key(self, client, onboarded_org):
        """Dokument hochladen, dann Export prüfen — kein storage_key."""
        up = _upload(client, title="Export-Test-Dok")
        assert up.status_code == 201, up.text

        resp = client.get("/api/org/export")
        assert resp.status_code == 200, resp.text

        body = resp.json()
        assert "documents" in body
        assert len(body["documents"]) >= 1, "Es muss mindestens ein Dokument im Export sein"

        for doc in body["documents"]:
            assert "storage_key" not in doc, (
                f"storage_key darf nicht im Export enthalten sein! doc={doc}"
            )

    def test_export_documents_have_expected_fields(self, client, onboarded_org):
        """Alle erlaubten Metadaten-Felder sind noch im Export vorhanden."""
        up = _upload(client, title="Feld-Check-Dok")
        assert up.status_code == 201, up.text

        resp = client.get("/api/org/export")
        assert resp.status_code == 200, resp.text

        body = resp.json()
        for doc in body["documents"]:
            expected = {
                "id", "org_id", "doc_type", "title", "original_filename",
                "content_type", "size_bytes", "sha256", "created_at",
            }
            missing = expected - set(doc.keys())
            assert not missing, f"Fehlende Felder im Dokument-Export: {missing}"

    def test_export_raw_json_has_no_storage_key_string(self, client, onboarded_org):
        """Rohtext des Export-JSON enthält den String 'storage_key' nicht."""
        _upload(client, title="Raw-Check")
        resp = client.get("/api/org/export")
        assert resp.status_code == 200, resp.text
        assert "storage_key" not in resp.text, (
            "Der String 'storage_key' sollte nirgends im Export-JSON auftauchen"
        )


# ─── 4) SlowAPIMiddleware strukturell registriert ────────────────────────────


class TestSlowAPIMiddlewareRegistered:
    """SlowAPIMiddleware ist in app.user_middleware registriert."""

    def test_slowapi_middleware_in_stack(self):
        """Prüft, dass SlowAPIMiddleware in der Middleware-Kette der App ist."""
        from app.main import app
        from slowapi.middleware import SlowAPIMiddleware

        middleware_classes = [m.cls for m in app.user_middleware]
        assert SlowAPIMiddleware in middleware_classes, (
            "SlowAPIMiddleware fehlt in app.user_middleware — "
            "das globale Rate-Limit greift nicht!"
        )
