"""Migrations-Tests fuer atlas_reife_set_default.py (ADR 0005).

Stellt sicher:
1. YAMLs ohne atlas_reife bekommen 'entwurf'.
2. Kuratierte P0-IDs landen auf 'review'.
3. Bestehende 'freigegeben'-Werte werden NICHT runtergestuft.
4. Re-Run ist idempotent.
"""
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "scripts" / "atlas_reife_set_default.py"
)


def _seed_atlas(tmp_path: Path) -> Path:
    """Baut einen Mini-Atlas mit Pflicht-YAMLs in verschiedenen Zustaenden."""
    atlas = tmp_path / "atlas"
    pflichten = atlas / "pflichten" / "arbeitsschutz"
    pflichten.mkdir(parents=True)

    # Minimal-Schema, damit das Migrations-Skript nicht ueber einen
    # leeren atlas/pflichten-Pfad stolpert.
    schema_path = atlas / "pflichten" / "_schema.json"
    schema_path.write_text("{}", encoding="utf-8")

    def _write(name: str, payload: dict) -> Path:
        f = pflichten / f"{name}.yaml"
        f.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return f

    # 1) Ohne atlas_reife
    _write("legacy-ohne-reife", {
        "id": "legacy-ohne-reife",
        "titel": "Legacy",
        "kategorie": "arbeitsschutz",
        "status": {"vorlage_vorhanden": False, "in_produkt": False},
    })
    # 2) Bereits entwurf
    _write("schon-entwurf", {
        "id": "schon-entwurf",
        "titel": "Existing draft",
        "status": {"vorlage_vorhanden": False, "in_produkt": False, "atlas_reife": "entwurf"},
    })
    # 3) Bereits freigegeben — darf NICHT zurueckgestuft werden
    _write("schon-freigegeben", {
        "id": "schon-freigegeben",
        "titel": "Released",
        "status": {"vorlage_vorhanden": True, "in_produkt": True, "atlas_reife": "freigegeben"},
    })
    # 4) Eine kuratierte P0-ID (muss in P0_REVIEW_IDS des Migrations-Scripts
    #    stehen) — wir nehmen 'versorgungsvertrag-72-sgbxi'.
    _write("versorgungsvertrag-72-sgbxi", {
        "id": "versorgungsvertrag-72-sgbxi",
        "titel": "Versorgungsvertrag",
        "status": {"vorlage_vorhanden": False, "in_produkt": False, "atlas_reife": "entwurf"},
    })
    return atlas


def _run_migration(atlas_root: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--atlas-root", str(atlas_root), *extra],
        capture_output=True, text=True,
    )


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class TestAtlasReifeMigration:
    def test_legacy_bekommt_entwurf(self, tmp_path: Path):
        atlas = _seed_atlas(tmp_path)
        proc = _run_migration(atlas)
        assert proc.returncode == 0, proc.stderr
        legacy = _load(atlas / "pflichten" / "arbeitsschutz" / "legacy-ohne-reife.yaml")
        assert legacy["status"]["atlas_reife"] == "entwurf"

    def test_freigegeben_wird_nicht_zurueckgestuft(self, tmp_path: Path):
        atlas = _seed_atlas(tmp_path)
        proc = _run_migration(atlas)
        assert proc.returncode == 0, proc.stderr
        freigegeben = _load(
            atlas / "pflichten" / "arbeitsschutz" / "schon-freigegeben.yaml"
        )
        assert freigegeben["status"]["atlas_reife"] == "freigegeben"

    def test_p0_id_wird_auf_review_gehoben(self, tmp_path: Path):
        atlas = _seed_atlas(tmp_path)
        proc = _run_migration(atlas)
        assert proc.returncode == 0, proc.stderr
        vv = _load(atlas / "pflichten" / "arbeitsschutz" / "versorgungsvertrag-72-sgbxi.yaml")
        assert vv["status"]["atlas_reife"] == "review", (
            "Kuratierte P0-ID muss auf review gehoben werden — sonst leeres Cockpit."
        )

    def test_re_run_ist_idempotent(self, tmp_path: Path):
        atlas = _seed_atlas(tmp_path)
        proc1 = _run_migration(atlas)
        before = (atlas / "pflichten" / "arbeitsschutz" / "schon-entwurf.yaml").read_text(encoding="utf-8")
        proc2 = _run_migration(atlas)
        after = (atlas / "pflichten" / "arbeitsschutz" / "schon-entwurf.yaml").read_text(encoding="utf-8")
        assert proc1.returncode == 0 and proc2.returncode == 0
        assert before == after, "Re-Run hat schon-entwurf-YAML veraendert"

    def test_dry_run_schreibt_nicht(self, tmp_path: Path):
        atlas = _seed_atlas(tmp_path)
        before = (atlas / "pflichten" / "arbeitsschutz" / "legacy-ohne-reife.yaml").read_text(encoding="utf-8")
        proc = _run_migration(atlas, "--dry-run")
        after = (atlas / "pflichten" / "arbeitsschutz" / "legacy-ohne-reife.yaml").read_text(encoding="utf-8")
        assert proc.returncode == 0, proc.stderr
        assert before == after, "Dry-Run hat YAML geschrieben"


# ─── Real-Snapshot: jede YAML hat ein atlas_reife ───────────────────────────

ATLAS_PATH = Path(__file__).resolve().parents[2] / "atlas"

requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt",
)


@requires_atlas
class TestRealAtlasHasReife:
    def test_jede_yaml_hat_atlas_reife(self):
        missing: list[str] = []
        for yf in (ATLAS_PATH / "pflichten").rglob("*.yaml"):
            if yf.name.startswith("_"):
                continue
            data = yaml.safe_load(yf.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            r = data.get("status", {}).get("atlas_reife")
            if r not in ("entwurf", "review", "freigegeben", "ueberarbeitung"):
                missing.append(f"{yf.name}: {r!r}")
        assert not missing, (
            f"{len(missing)} Pflicht-YAMLs ohne gueltiges atlas_reife:\n  "
            + "\n  ".join(missing[:10])
        )
