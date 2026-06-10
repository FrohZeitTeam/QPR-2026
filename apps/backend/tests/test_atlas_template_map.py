"""Konsistenz der kuratierten Pflicht→Generator-Vorlagen-Map (A7).

Erzwingt: jede gemappte Pflicht-ID existiert im Atlas-Snapshot (Master, kein
Alias), jeder Template-Key existiert im Dokument-Generator, und keine Pflicht
ist gleichzeitig gemappt UND als extern/nicht-sinnvoll klassifiziert.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from app.services import atlas_template_map as atm
from app.services.document_generator import list_templates

_ATLAS_PFLICHTEN = Path(__file__).resolve().parent.parent / "atlas" / "pflichten"

requires_atlas = pytest.mark.skipif(
    not _ATLAS_PFLICHTEN.exists(), reason="Atlas-Snapshot nicht vorhanden"
)


def _master_ids() -> set[str]:
    ids: set[str] = set()
    for p in _ATLAS_PFLICHTEN.rglob("*.yaml"):
        if p.name == "_index.yaml":
            continue
        d = yaml.safe_load(p.open(encoding="utf-8"))
        if isinstance(d, dict) and d.get("id") and not d.get("alias_of"):
            ids.add(d["id"])
    return ids


def test_alle_template_keys_existieren_im_generator():
    known = {t.id for t in list_templates("1a")} | {t.id for t in list_templates("1b")}
    unbekannt = {
        key
        for keys in atm.GENERATOR_VORLAGEN.values()
        for key in keys
        if key not in known
    }
    assert not unbekannt, f"Unbekannte Generator-Template-Keys: {sorted(unbekannt)}"


@requires_atlas
def test_alle_gemappten_pflicht_ids_existieren_im_atlas():
    ids = _master_ids()
    fehlend = [p for p in atm.GENERATOR_VORLAGEN if p not in ids]
    assert not fehlend, f"Gemappte Pflicht-IDs ohne Atlas-Treffer: {fehlend}"


@requires_atlas
def test_alle_beschaffungs_ids_existieren_im_atlas():
    ids = _master_ids()
    fehlend = [p for p in atm.BESCHAFFUNG if p not in ids]
    assert not fehlend, f"Klassifizierte Pflicht-IDs ohne Atlas-Treffer: {fehlend}"


def test_keine_pflicht_doppelt_klassifiziert():
    doppelt = set(atm.GENERATOR_VORLAGEN) & set(atm.BESCHAFFUNG)
    assert not doppelt, f"Gleichzeitig gemappt und klassifiziert: {sorted(doppelt)}"


@requires_atlas
def test_coverage_kennzahlen():
    """Dokumentiert den Abdeckungs-Stand — schlägt an, wenn die Map schrumpft."""
    stats = atm.coverage_stats(_master_ids())
    assert stats["mit_generator_vorlage"] >= 80, stats
    assert stats["extern"] >= 60, stats
    assert stats["nicht_sinnvoll"] >= 20, stats
