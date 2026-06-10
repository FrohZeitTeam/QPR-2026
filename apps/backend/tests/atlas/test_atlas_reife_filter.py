"""Tests fuer den Atlas-Reifegrad-Filter (ADR 0005).

Der Live-Cockpit-Filter darf 'entwurf'-Pflichten NIE durchlassen — diese
sind juristisch ungepruefte KI-Recherche und wuerden Famora gegenueber
Kunden haftbar machen. Admin-/R&D-Endpoints duerfen sie sehen. Der
Settings-Override 'atlas_reife_filter=all' hebt den Filter komplett auf
(nur fuer Dev/Tests).
"""
from datetime import date
from pathlib import Path

import pytest

from app.atlas.loader import AtlasRepository, _reife_of, load_atlas
from app.atlas.models import (
    Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle,
)


def _make_pflicht(pid: str, reife: str) -> Pflicht:
    """Synthetische Pflicht mit gewuenschtem atlas_reife im extra-status-Block."""
    return Pflicht(
        id=pid,
        titel=f"Test {pid}",
        kategorie="arbeitsschutz",
        quelle=Quelle(gesetz="X", link="https://example.com", abgerufen=date(2026, 5, 31)),
        geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS,
            beschreibung="Test-Beschreibung mit genug Zeichen",
            verantwortlich=["inhaber"],
            frequenz="jaehrlich",
        ),
        # extra="allow" laesst diesen Block stehen — der Loader-Helper
        # _reife_of liest atlas_reife genau hier.
        status={"vorlage_vorhanden": False, "in_produkt": False, "atlas_reife": reife},
    )


def _make_repo(entries: list[tuple[str, str]], mode: str = "live") -> AtlasRepository:
    repo = AtlasRepository(atlas_path=Path("/tmp/x"))  # noqa: S108 — Atlas-Pfad irrelevant fuer den Test
    repo.reife_filter_mode = mode
    for pid, reife in entries:
        repo.pflichten_by_id[pid] = _make_pflicht(pid, reife)
    return repo


class TestMasterPflichtenLiveFilter:
    def test_blendet_entwurf_aus(self):
        repo = _make_repo([
            ("p-entwurf-1", "entwurf"),
            ("p-review-1", "review"),
            ("p-freigegeben-1", "freigegeben"),
        ])
        ids = {p.id for p in repo.master_pflichten}
        assert ids == {"p-review-1", "p-freigegeben-1"}
        assert "p-entwurf-1" not in ids

    def test_leerer_atlas_liefert_leere_liste(self):
        repo = _make_repo([])
        assert repo.master_pflichten == []

    def test_nur_entwurf_im_atlas_liefert_leer(self):
        # Worst-Case bei Launch: alle Pflichten noch entwurf → Cockpit leer.
        repo = _make_repo([("p1", "entwurf"), ("p2", "entwurf")])
        assert repo.master_pflichten == []

    def test_fallback_fuer_pflicht_ohne_reife_feld(self):
        # Aelteres YAML ohne atlas_reife → _reife_of returns 'entwurf' → ausgeblendet.
        repo = AtlasRepository(atlas_path=Path("/tmp/x"))  # noqa: S108
        # Pflicht ohne status-Block im extras
        repo.pflichten_by_id["legacy"] = Pflicht(
            id="legacy",
            titel="Legacy",
            kategorie="arbeitsschutz",
            quelle=Quelle(gesetz="X", link="https://x", abgerufen=date(2026, 5, 31)),
            geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
            pflicht=PflichtInhalt(
                art=PflichtArt.NACHWEIS,
                beschreibung="Test-Beschreibung mit genug Zeichen",
                verantwortlich=["inhaber"], frequenz="jaehrlich",
            ),
        )
        assert _reife_of(repo.pflichten_by_id["legacy"]) == "entwurf"
        assert repo.master_pflichten == []  # entwurf wird ausgeblendet

    def test_admin_override_mode_all_liefert_alles(self):
        repo = _make_repo([
            ("p-entwurf", "entwurf"),
            ("p-review", "review"),
            ("p-freigegeben", "freigegeben"),
        ], mode="all")
        ids = {p.id for p in repo.master_pflichten}
        assert ids == {"p-entwurf", "p-review", "p-freigegeben"}

    def test_aliase_werden_immer_ausgeblendet(self):
        repo = _make_repo([("master", "freigegeben")])
        alias = _make_pflicht("alias-1", "freigegeben")
        alias.alias_of = "master"
        repo.pflichten_by_id["alias-1"] = alias
        ids = {p.id for p in repo.master_pflichten}
        assert "alias-1" not in ids
        assert "master" in ids


class TestGetAllIncludingEntwurf:
    def test_enthaelt_alle_reifegrade(self):
        repo = _make_repo([
            ("p-entwurf", "entwurf"),
            ("p-review", "review"),
            ("p-freigegeben", "freigegeben"),
        ])
        ids = {p.id for p in repo.get_all_including_entwurf()}
        assert ids == {"p-entwurf", "p-review", "p-freigegeben"}

    def test_blendet_aliase_aus(self):
        repo = _make_repo([("master", "entwurf")])
        alias = _make_pflicht("alias-1", "entwurf")
        alias.alias_of = "master"
        repo.pflichten_by_id["alias-1"] = alias
        ids = {p.id for p in repo.get_all_including_entwurf()}
        assert ids == {"master"}


class TestReifeStats:
    def test_stats_counten_korrekt(self):
        repo = _make_repo([
            ("p1", "entwurf"),
            ("p2", "entwurf"),
            ("p3", "review"),
            ("p4", "freigegeben"),
            ("p5", "ueberarbeitung"),
        ])
        stats = repo.reife_stats()
        assert stats == {
            "entwurf": 2, "review": 1, "freigegeben": 1, "ueberarbeitung": 1, "gesamt": 5,
        }

    def test_stats_ignorieren_aliase(self):
        repo = _make_repo([("master", "review")])
        alias = _make_pflicht("alias", "review")
        alias.alias_of = "master"
        repo.pflichten_by_id["alias"] = alias
        stats = repo.reife_stats()
        assert stats["gesamt"] == 1


# ─── Real-Atlas-Integration (Snapshot-basiert) ────────────────────────────────

ATLAS_PATH = Path(__file__).resolve().parents[2] / "atlas"

requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


@requires_atlas
class TestRealAtlasReifeBootstrap:
    """Live-Bootstrap: nach Migration MUESSEN ca. 30 P0-Pflichten review sein,
    damit das Live-Cockpit nicht leer ist."""

    def test_live_cockpit_nicht_leer(self):
        repo = load_atlas(strict=False)  # Default 'live'
        live = repo.master_pflichten
        assert len(live) >= 20, (
            f"Live-Cockpit hat nur {len(live)} Pflichten — Migration nicht gelaufen?"
        )

    def test_live_enthaelt_keine_entwuerfe(self):
        repo = load_atlas(strict=False)
        for p in repo.master_pflichten:
            assert _reife_of(p) in ("review", "freigegeben"), (
                f"Pflicht {p.id} hat atlas_reife={_reife_of(p)} — darf nicht live sein"
            )

    def test_admin_sicht_mindestens_so_gross_wie_live(self):
        repo = load_atlas(strict=False)
        live = repo.master_pflichten
        admin = repo.get_all_including_entwurf()
        # Admin (alle Reifegrade) ist immer eine Obermenge der Live-Sicht
        # (nur review/freigegeben). Strikt groesser gilt NUR, solange es noch
        # entwurf/ueberarbeitung-Pflichten gibt — sobald der gesamte Korpus auf
        # review oder hoeher steht (Ziel-Zustand!), sind beide gleich gross.
        # Korrektes Invariant ist daher >=, nicht >.
        assert len(admin) >= len(live), (
            "Admin-Sicht darf nie KLEINER sein als Live — sonst stimmt der Filter nicht"
        )
        # Defensiv: kein entwurf darf je in der Live-Sicht landen.
        assert all(_reife_of(p) in ("review", "freigegeben") for p in live)

    def test_reife_stats_summieren_zur_gesamtzahl(self):
        repo = load_atlas(strict=False)
        s = repo.reife_stats()
        assert (
            s["entwurf"] + s["review"] + s["freigegeben"] + s["ueberarbeitung"]
            == s["gesamt"]
        )
        # Seit der Sammelfreigabe 06/2026 (externer Anwalts-Review) ist der
        # Live-Kanon vollstaendig freigegeben; review dient nur noch als
        # Durchgangsstatus fuer kuenftige Neu-Pflichten.
        assert s["freigegeben"] >= 300, (
            f"Erwartet >=300 freigegebene Pflichten, gefunden {s['freigegeben']}"
        )
        assert s["entwurf"] == 0, "Kein entwurf darf im Snapshot liegen"
