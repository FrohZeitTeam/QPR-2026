"""Tests für GET /api/atlas/killer-kit (Issue #277).

Endpunkt ist public — kein Auth nötig. Liest Top-15-Imposter-Pflichten aus
scope/inventar.yaml mit uebersehen_risiko: true.
"""
from __future__ import annotations

from pathlib import Path

import pytest


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "scope" / "inventar.yaml").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


def _ensure_atlas_loaded(client):
    """Forciert den Boot-Hook explizit (TestClient ruft startup einmal beim
    Context-Enter; wir setzen hier sicher den Repo)."""
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None
    # Cache zwischen Test-Modulen invalidieren — sonst sieht ein vorheriger
    # Test mit atlas_repo=None einen leeren Cache-Eintrag.
    from app.api import atlas_public
    atlas_public._CACHE.clear()


def _force_atlas_none(client):
    client.app.state.atlas_repo = None
    from app.api import atlas_public
    atlas_public._CACHE.clear()


class TestKillerKitEndpoint:
    @requires_atlas
    def test_liefert_liste_max_15_eintraege(self, client):
        _ensure_atlas_loaded(client)
        r = client.get("/api/atlas/killer-kit")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        # Es müssen genau 15 sein (Atlas hat >100 uebersehen_risiko=True-Einträge).
        assert len(data) == 15, f"Erwartet 15 Einträge, fand {len(data)}"

    @requires_atlas
    def test_alle_eintraege_haben_pflicht_felder(self, client):
        _ensure_atlas_loaded(client)
        r = client.get("/api/atlas/killer-kit")
        assert r.status_code == 200
        data = r.json()
        for item in data:
            assert isinstance(item["id"], str) and item["id"]
            assert isinstance(item["titel"], str) and item["titel"]
            assert isinstance(item["kategorie"], str) and item["kategorie"]
            assert isinstance(item["quelle_knapp"], str) and item["quelle_knapp"]
            assert isinstance(item["sanktion"], str) and item["sanktion"]
            assert isinstance(item["hinweis"], str) and item["hinweis"]
            # tier ist optional, aber wenn gesetzt: A/B/C
            if item["tier"] is not None:
                assert item["tier"] in ("A", "B", "C")

    @requires_atlas
    def test_alle_eintraege_sind_uebersehen_risiko_aus_inventar(self, client):
        """Die zurückgegebenen IDs müssen wirklich uebersehen_risiko: true im
        Inventar haben — sonst rendert das Marketing-Asset falsche Pflichten."""
        _ensure_atlas_loaded(client)
        import yaml
        inventar = yaml.safe_load(
            (ATLAS_PATH / "scope" / "inventar.yaml").read_text(encoding="utf-8")
        )
        uebersehen_ids = {
            e["id_vorschlag"]
            for e in inventar
            if isinstance(e, dict) and e.get("uebersehen_risiko") is True
        }
        r = client.get("/api/atlas/killer-kit")
        data = r.json()
        for item in data:
            assert item["id"] in uebersehen_ids, (
                f"{item['id']} fehlt im uebersehen_risiko-Bucket — "
                f"Sortier-Filter fehlerhaft."
            )

    @requires_atlas
    def test_sortierung_nach_geldbusse_bzw_risiko(self, client):
        """Erster Eintrag muss mindestens so 'kritisch' sein wie der letzte
        — also nicht zufällig sortiert. Schwacher Smoke-Check, weil exakte
        Reihenfolge an Atlas-Daten hängt.
        """
        _ensure_atlas_loaded(client)
        r = client.get("/api/atlas/killer-kit")
        data = r.json()
        # Mindestens ein konkreter Bußgeld-Eintrag in den Top 5 erwartet
        # (Atlas hat z.B. arbeitszeiterfassung mit 30k €).
        top5 = data[:5]
        assert any("€" in item["sanktion"] for item in top5), (
            "Erwartet mindestens einen konkret bezifferten Bußgeld-Eintrag in Top 5"
        )

    def test_503_wenn_atlas_repo_none(self, client):
        _force_atlas_none(client)
        r = client.get("/api/atlas/killer-kit")
        assert r.status_code == 503
        assert "Atlas" in r.json()["detail"]

    @requires_atlas
    def test_public_kein_auth_noetig(self, client):
        """Endpunkt ist explizit public — auch ohne Login muss er 200 liefern.
        Der TestClient hat per Default keine Auth-Cookies."""
        _ensure_atlas_loaded(client)
        # Sicherstellen: keine Cookies vorhanden
        client.cookies.clear()
        r = client.get("/api/atlas/killer-kit")
        assert r.status_code == 200, r.text
