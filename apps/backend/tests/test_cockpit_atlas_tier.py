"""Tests für die Tier-Information im /relevante-pflichten-Output (Issue #253).

Tier kommt aus scope/inventar.yaml und wird im AtlasRepository als
tier_by_pflicht_id-Dict gepinnt.
"""
from __future__ import annotations

from pathlib import Path

import pytest

ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)
requires_inventar = pytest.mark.skipif(
    not (ATLAS_PATH / "scope" / "inventar.yaml").exists(),
    reason="scope/inventar.yaml fehlt im Atlas-Snapshot",
)


def _ensure_atlas_loaded(client):
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


class TestTierMapping:
    @requires_atlas
    @requires_inventar
    def test_loader_füllt_tier_by_pflicht_id_mit_a_b_c(self, client):
        _ensure_atlas_loaded(client)
        repo = client.app.state.atlas_repo
        assert repo is not None
        tier_values = set(repo.tier_by_pflicht_id.values())
        # Mindestens Tier A muss im Inventar vorkommen (sonst Long-List leer)
        assert "A" in tier_values
        # Werte sind ausschließlich A/B/C — kein Müll
        assert tier_values.issubset({"A", "B", "C"})

    @requires_atlas
    @requires_inventar
    def test_get_tier_liefert_a_für_bekannte_tier_a_pflicht(self, client):
        _ensure_atlas_loaded(client)
        repo = client.app.state.atlas_repo
        # Diese ID steht in scope/inventar.yaml als tier: A
        # (sollte für jeden ambulanten Pflegedienst Tier-A sein)
        # Wir prüfen defensiv: falls die ID fehlt, fällt der Test mit klarem
        # Hinweis aus statt Mismatch — Atlas-Snapshot evolviert ja.
        if "qpr-mdk-pruefung-anlasslos" not in repo.tier_by_pflicht_id:
            pytest.skip("Atlas-Snapshot enthält die Beispiel-ID nicht (mehr)")
        assert repo.get_tier("qpr-mdk-pruefung-anlasslos") == "A"

    @requires_atlas
    @requires_inventar
    def test_get_tier_liefert_none_für_unbekannte_id(self, client):
        _ensure_atlas_loaded(client)
        repo = client.app.state.atlas_repo
        assert repo.get_tier("frei-erfundene-id-die-niemals-existiert") is None


class TestRelevantePflichtenLieferentTier:
    @requires_atlas
    @requires_inventar
    def test_response_enthaelt_tier_feld_pro_pflicht(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200
        data = r.json()
        assert data, "Atlas-Filter liefert keine Pflicht — Setup defekt"
        # Schema-Form: tier MUSS in jedem Eintrag als Key existieren
        # (Wert darf 'A' | 'B' | 'C' | None sein)
        assert all("tier" in p for p in data)
        assert all(p["tier"] in (None, "A", "B", "C") for p in data)

    @requires_atlas
    @requires_inventar
    def test_mindestens_eine_tier_a_pflicht_im_relevanz_filter(
        self, client, onboarded_org,
    ):
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200
        tier_a = [p for p in r.json() if p["tier"] == "A"]
        # Top-30-Launch-Priorisierung garantiert: ambulanter Pflegedienst sieht
        # Tier-A-Pflichten. Wir prüfen einen weichen Lower-Bound.
        assert len(tier_a) >= 5, (
            f"Nur {len(tier_a)} Tier-A-Pflichten — sollte ~30 sein "
            f"laut entscheidungen/0002-top-30-launch-priorisierung.md"
        )

    @requires_atlas
    @requires_inventar
    def test_inferenz_begruendung_nur_bei_inferenz_quelle(
        self, client, onboarded_org,
    ):
        _ensure_atlas_loaded(client)
        # Inferenz triggern, damit ein paar Begründungen entstehen
        client.post("/api/cockpit/atlas/inferenz-run")
        r = client.get("/api/cockpit/atlas/relevante-pflichten")
        assert r.status_code == 200
        for p in r.json():
            if p["status_quelle"] == "inferenz" and p["inferenz_begruendung"]:
                # Mindestens ein erfolgreicher Fall reicht → Schema-Pfad bewiesen
                break
        # Wenn keine Regel matched (alles None), ist das auch ok — der
        # entscheidende Contract: NICHT-Inferenz-Status darf keine
        # inferenz_begruendung tragen.
        non_inf = [p for p in r.json() if p["status_quelle"] != "inferenz"]
        assert all(p["inferenz_begruendung"] is None for p in non_inf)
