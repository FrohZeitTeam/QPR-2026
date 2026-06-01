"""Tests fuer die Atlas-Template-File-Infrastructure.

Deckt:
- ``AtlasRepository.templates_for_pflicht`` (leer / gefuellt)
- Download-Endpoint streamt File mit korrektem MIME
- Auth-Gate Inhaber/QMB
- Detail-Endpoint liefert das ``templates``-Feld
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from app.atlas.loader import (
    TemplateInfo,
    _load_templates_index,
    AtlasRepository,
    load_atlas,
)
from app.models.organization import Organization
from app.models.user import User


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


# ─── Loader-Unit-Tests (kein FastAPI) ──────────────────────────────────────


def _make_repo_with_templates(tmp_path: Path) -> AtlasRepository:
    """Baut einen minimalen Atlas-Pfad mit einem Templates-Verzeichnis und
    laesst den Loader sein Templates-Index-Stueck darueber laufen."""
    (tmp_path / "templates" / "pflicht-a").mkdir(parents=True)
    (tmp_path / "templates" / "pflicht-a" / "aushang.html").write_text(
        "<html><body>Aushang fuer {{ org_name }}</body></html>",
        encoding="utf-8",
    )
    (tmp_path / "templates" / "pflicht-a" / "_meta.yaml").write_text(
        yaml.safe_dump({
            "pflicht_id": "pflicht-a",
            "templates": [{
                "kind": "aushang",
                "format": "html",
                "dateiname": "aushang.html",
                "titel": "Test-Aushang",
                "variablen": ["org_name"],
                "last_review": "2026-05-30",
            }],
        }),
        encoding="utf-8",
    )
    # Default-Stub
    (tmp_path / "templates" / "_default").mkdir(parents=True)
    (tmp_path / "templates" / "_default" / "stub.html").write_text(
        "<html><body>Stub</body></html>", encoding="utf-8",
    )

    repo = AtlasRepository(atlas_path=tmp_path)
    _load_templates_index(tmp_path, repo, strict=False)
    return repo


class TestTemplatesForPflicht:
    def test_leere_liste_fuer_unbekannte_pflicht(self, tmp_path):
        repo = _make_repo_with_templates(tmp_path)
        assert repo.templates_for_pflicht("ex-istiert-nicht") == []

    def test_liefert_korrekte_liste(self, tmp_path):
        repo = _make_repo_with_templates(tmp_path)
        templates = repo.templates_for_pflicht("pflicht-a")
        assert len(templates) == 1
        t = templates[0]
        assert isinstance(t, TemplateInfo)
        assert t.kind == "aushang"
        assert t.format == "html"
        assert t.titel == "Test-Aushang"
        assert "org_name" in t.variablen
        assert t.last_review == "2026-05-30"
        assert t.datei_pfad.exists()

    def test_default_stub_wird_separat_erkannt(self, tmp_path):
        repo = _make_repo_with_templates(tmp_path)
        # Default landet NICHT unter pflicht_id "_default" im normalen Index.
        assert "_default" not in repo.templates_by_pflicht_id
        assert repo.default_template is not None
        assert repo.default_template.kind == "stub"

    def test_auto_titel_ohne_meta_yaml(self, tmp_path):
        (tmp_path / "templates" / "pflicht-b").mkdir(parents=True)
        (tmp_path / "templates" / "pflicht-b" / "konzept.html").write_text(
            "x", encoding="utf-8",
        )
        repo = AtlasRepository(atlas_path=tmp_path)
        _load_templates_index(tmp_path, repo, strict=False)
        templates = repo.templates_for_pflicht("pflicht-b")
        assert len(templates) == 1
        # Auto-Titel-Konvention
        assert templates[0].titel == "pflicht-b / konzept"

    def test_unbekannter_kind_wird_uebersprungen(self, tmp_path):
        (tmp_path / "templates" / "pflicht-c").mkdir(parents=True)
        (tmp_path / "templates" / "pflicht-c" / "weirdkind.html").write_text(
            "x", encoding="utf-8",
        )
        (tmp_path / "templates" / "pflicht-c" / "aushang.txt").write_text(
            "x", encoding="utf-8",
        )
        repo = AtlasRepository(atlas_path=tmp_path)
        _load_templates_index(tmp_path, repo, strict=False)
        # Nichts Erkanntes -> Pflicht taucht NICHT im Index auf.
        assert repo.templates_for_pflicht("pflicht-c") == []

    @requires_atlas
    def test_beispiel_templates_aus_repo_landen_im_index(self):
        """Smoketest gegen den echten Atlas-Snapshot — die 3 Demo-Templates
        sind vorhanden, sobald der Loader durchgelaufen ist."""
        repo = load_atlas(strict=False)
        assert repo.templates_for_pflicht("asr-a22-brandschutzhelfer")
        assert repo.templates_for_pflicht("ifsg-hygieneplan-§36")
        assert repo.templates_for_pflicht("expertenstandard-schmerzmanagement-dnqp")


# ─── API-Tests ──────────────────────────────────────────────────────────────


def _ensure_atlas_loaded(client):
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


class TestDetailLiefertTemplates:
    @requires_atlas
    def test_detail_brandschutz_enthaelt_templates(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        pid = "asr-a22-brandschutzhelfer"
        r = client.get(f"/api/cockpit/atlas/pflicht/{pid}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "templates" in body
        kinds = [t["kind"] for t in body["templates"]]
        assert "aushang" in kinds
        first = body["templates"][0]
        assert first["download_url"].endswith(f"/template/{pid}/{first['kind']}")

    @requires_atlas
    def test_detail_pflicht_ohne_templates_leere_liste(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        # Eine Pflicht, fuer die wir SICHER keine Vorlage angelegt haben.
        # Falls die qm-research jemals dafuer eine Vorlage liefert, hier eine
        # andere Pflicht-ID ohne Templates-Verzeichnis einsetzen.
        repo = client.app.state.atlas_repo
        pflicht_ohne = next(
            (p.id for p in repo.master_pflichten
             if not repo.templates_for_pflicht(p.id)),
            None,
        )
        assert pflicht_ohne is not None, "Setup-Fehler: kein Beispiel-Kandidat"
        r = client.get(f"/api/cockpit/atlas/pflicht/{pflicht_ohne}")
        assert r.status_code == 200, r.text
        assert r.json()["templates"] == []


class TestDownloadEndpoint:
    @requires_atlas
    def test_streamt_html_template(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get(
            "/api/cockpit/atlas/template/asr-a22-brandschutzhelfer/aushang",
        )
        assert r.status_code == 200, r.text
        ctype = r.headers["content-type"]
        assert "text/html" in ctype
        assert b"Brandschutzhelfer" in r.content

    @requires_atlas
    def test_unbekannter_kind_liefert_404(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get(
            "/api/cockpit/atlas/template/asr-a22-brandschutzhelfer/sop",
        )
        assert r.status_code == 404

    @requires_atlas
    def test_unbekannte_pflicht_liefert_404(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get(
            "/api/cockpit/atlas/template/gibts-nicht-xyz/aushang",
        )
        assert r.status_code == 404


class TestAuthGate:
    @requires_atlas
    def test_ohne_session_unauthorized(self, client):
        """Ohne Cookie-Session liefert der Download-Endpoint kein File aus."""
        _ensure_atlas_loaded(client)
        r = client.get(
            "/api/cockpit/atlas/template/asr-a22-brandschutzhelfer/aushang",
        )
        # require_role ohne Auth → 401 oder 403, je nach Auth-Stack.
        assert r.status_code in (401, 403), r.text

    @requires_atlas
    def test_detail_ohne_session_unauthorized(self, client):
        _ensure_atlas_loaded(client)
        r = client.get(
            "/api/cockpit/atlas/pflicht/asr-a22-brandschutzhelfer",
        )
        assert r.status_code in (401, 403), r.text
