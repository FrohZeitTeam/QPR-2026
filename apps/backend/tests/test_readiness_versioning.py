"""Tests für die jährliche Versionierung der Readiness-Checks (#Versionierung).

Deckt ab: pruefjahr beim Anlegen (explizit + Default), Sichtbarkeit in
Liste/Detail, und den Jahres-Verlauf (/verlauf) mit Score-Delta + QB-Veränderung.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from seed.seed_checklists import seed_from_files


@pytest.fixture()
def seeded_client(client, db_session, onboarded_org):
    seed_from_files(db_session)
    return client


def _complete(client, ref) -> None:
    resp = client.post(f"/api/readiness/assessments/{ref}/complete")
    assert resp.status_code == 200, resp.text


def _create_completed_for_year(client, jahr: int):
    """Legt einen Check fürs Jahr an und schließt ihn ab (kein aktiver darf offen sein)."""
    resp = client.post("/api/readiness/assessments", json={"pruefjahr": jahr})
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["pruefjahr"] == jahr
    _complete(client, body["public_token"])
    return body


class TestPruefjahrAnlegen:
    def test_explicit_pruefjahr_returned(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={"pruefjahr": 2027})
        assert resp.status_code == 201, resp.text
        assert resp.json()["pruefjahr"] == 2027

    def test_default_pruefjahr_is_current_year(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={})
        assert resp.status_code == 201, resp.text
        assert resp.json()["pruefjahr"] == datetime.utcnow().year

    def test_pruefjahr_out_of_range_rejected(self, seeded_client):
        resp = seeded_client.post("/api/readiness/assessments", json={"pruefjahr": 1999})
        assert resp.status_code == 422, resp.text

    def test_pruefjahr_in_detail_and_list(self, seeded_client):
        created = seeded_client.post(
            "/api/readiness/assessments", json={"pruefjahr": 2028}
        ).json()
        detail = seeded_client.get(
            f"/api/readiness/assessments/{created['public_token']}"
        ).json()
        assert detail["pruefjahr"] == 2028
        items = seeded_client.get("/api/readiness/assessments").json()
        assert any(a["pruefjahr"] == 2028 for a in items)


class TestVerlauf:
    def test_empty_when_no_completed(self, seeded_client):
        resp = seeded_client.get("/api/readiness/verlauf")
        assert resp.status_code == 200, resp.text
        assert resp.json() == {"jahre": [], "anzahl_jahre": 0}

    def test_one_entry_per_year_sorted_ascending(self, seeded_client):
        _create_completed_for_year(seeded_client, 2026)
        _create_completed_for_year(seeded_client, 2027)

        body = seeded_client.get("/api/readiness/verlauf").json()
        assert body["anzahl_jahre"] == 2
        years = [j["pruefjahr"] for j in body["jahre"]]
        assert years == [2026, 2027]  # aufsteigend
        # erstes Jahr hat kein Vorjahr-Delta
        assert body["jahre"][0]["score_delta"] is None
        # jeder Eintrag trägt QB-Ampeln + Gesamt-Ampel
        for j in body["jahre"]:
            assert "overall_ampel" in j
            assert isinstance(j["qb_ampeln"], dict)

    def test_latest_completed_wins_per_year(self, seeded_client):
        # Zwei abgeschlossene Checks im selben Jahr → nur der zuletzt abgeschlossene zählt.
        first = _create_completed_for_year(seeded_client, 2026)
        second = _create_completed_for_year(seeded_client, 2026)
        body = seeded_client.get("/api/readiness/verlauf").json()
        assert body["anzahl_jahre"] == 1
        assert body["jahre"][0]["assessment_id"] == second["id"]
        assert body["jahre"][0]["assessment_id"] != first["id"]

    def test_second_year_has_delta_and_qb_changes(self, seeded_client):
        _create_completed_for_year(seeded_client, 2026)
        _create_completed_for_year(seeded_client, 2027)
        body = seeded_client.get("/api/readiness/verlauf").json()
        zweite = body["jahre"][1]
        # score_delta ist gesetzt (0.0, da beide leer abgeschlossen) und qb_changes befüllt
        assert zweite["score_delta"] is not None
        assert set(zweite["qb_changes"].values()) <= {"besser", "schlechter", "gleich"}

    def test_verlauf_tenant_isolated(self, seeded_client, second_org_client, db_session):
        seed_from_files(db_session)
        _create_completed_for_year(seeded_client, 2026)
        # Org B sieht den Verlauf von Org A nicht.
        body_b = second_org_client.get("/api/readiness/verlauf").json()
        assert body_b["anzahl_jahre"] == 0
