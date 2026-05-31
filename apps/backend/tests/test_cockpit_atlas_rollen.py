"""Follow-up-Test aus Cross-Modell-Review (Issue #261).

Reviewer-Befund: GET /relevante-pflichten liefert verantwortlich-Feld
(siehe test_cockpit_atlas.test_liefert_verantwortlich_pro_pflicht).
Der Override-Endpunkt (POST /status) gibt das Feld ebenfalls aus —
dafür war bisher kein expliziter Test da. Ein Inplace-Update darf die
Liste nicht stillschweigend leeren.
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


def _pick_known_pflicht_id_with_rollen(client) -> str:
    """Liefert die ID einer Pflicht aus dem Atlas, die mindestens eine
    verantwortliche Rolle hat. Sonst skip."""
    r = client.get("/api/cockpit/atlas/relevante-pflichten")
    assert r.status_code == 200
    for p in r.json():
        if p.get("verantwortlich"):
            return p["id"]
    pytest.skip("Keine Pflicht mit Rollen im Atlas-Snapshot — Test übersprungen")


@requires_atlas
class TestOverrideResponseRollen:
    def test_post_status_liefert_verantwortlich(self, client, onboarded_org):
        """Reviewer-Befund #261: Override-Response muss verantwortlich enthalten —
        sonst leert ein Inplace-Update im Frontend stillschweigend die Rollen-Liste."""
        _ensure_atlas_loaded(client)
        pid = _pick_known_pflicht_id_with_rollen(client)

        r = client.post(
            "/api/cockpit/atlas/status",
            json={"pflicht_id": pid, "status": "erfuellt", "grund": "Rollen-Test"},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "verantwortlich" in body, "verantwortlich-Feld fehlt im Override-Response"
        assert isinstance(body["verantwortlich"], list)
        assert len(body["verantwortlich"]) > 0, \
            "Override-Response hat leere Rollen-Liste — Frontend würde Rollen-Badges verlieren"
        for v in body["verantwortlich"]:
            assert isinstance(v, str)
