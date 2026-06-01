"""Tests fuer das Atlas-Glossar (Issue #69).

Voraussetzung: apps/backend/atlas/ ist als qm-research-Snapshot vorhanden.
Wenn der Atlas-Mount fehlt, werden die End-to-End-Tests uebersprungen.
"""
from __future__ import annotations

from pathlib import Path

import pytest


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


def _ensure_atlas_loaded(client):
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


def _force_atlas_none(client):
    client.app.state.atlas_repo = None


# ─── Service-Ebene ───────────────────────────────────────────────────────────

class TestExtractTerms:
    @requires_atlas
    def test_extrahiert_mindestens_30_terms(self):
        from app.atlas import load_atlas
        from app.services.atlas_glossar import extract_terms

        repo = load_atlas(strict=False)
        terms = extract_terms(repo, limit=50)

        assert isinstance(terms, list)
        assert len(terms) >= 30, (
            f"Erwartet >=30 Terms aus Atlas, gefunden {len(terms)}"
        )

    @requires_atlas
    def test_jeder_term_hat_definition_und_quelle(self):
        from app.atlas import load_atlas
        from app.services.atlas_glossar import extract_terms

        repo = load_atlas(strict=False)
        terms = extract_terms(repo, limit=50)

        for entry in terms:
            assert "term" in entry and entry["term"]
            assert "definition" in entry and entry["definition"]
            assert len(entry["definition"]) >= 3
            assert "source_pflicht_id" in entry
            assert entry["source_pflicht_id"] is None or isinstance(
                entry["source_pflicht_id"], str
            )

    @requires_atlas
    def test_enthaelt_typische_pflege_akronyme(self):
        from app.atlas import load_atlas
        from app.services.atlas_glossar import extract_terms

        repo = load_atlas(strict=False)
        terms = extract_terms(repo, limit=50)
        term_set = {t["term"].upper().replace(" ", "") for t in terms}

        # Mindestens 2 aus dieser Erwartungsmenge muessen auftauchen —
        # der genaue Bestand haengt vom Atlas-Snapshot ab.
        erwartete = {"KRINKO", "MDK", "MD", "SGBXI", "DGUV", "BGW", "IFSG", "RKI"}
        treffer = erwartete & term_set
        assert len(treffer) >= 2, (
            f"Erwartet mindestens 2 typische Akronyme im Glossar, "
            f"gefunden: {treffer}"
        )

    def test_returns_empty_for_none_repo(self):
        from app.services.atlas_glossar import extract_terms
        assert extract_terms(None) == []


# ─── API-Ebene ───────────────────────────────────────────────────────────────

class TestGlossarEndpoint:
    @requires_atlas
    def test_endpoint_liefert_glossar(self, client):
        _ensure_atlas_loaded(client)
        r = client.get("/api/atlas/glossar")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 30
        sample = data[0]
        assert "term" in sample
        assert "definition" in sample
        assert "source_pflicht_id" in sample

    def test_endpoint_503_wenn_atlas_fehlt(self, client):
        _force_atlas_none(client)
        r = client.get("/api/atlas/glossar")
        assert r.status_code == 503
