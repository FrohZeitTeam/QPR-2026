"""P2 §4.2 / AK 9 — Katalog-Code-Reconciliation (catalog_codes)."""

from __future__ import annotations

import pytest

from app.services.document_generator import REGISTRY
from app.services.item_template_map import _MAP_1A, _MAP_1B
from app.services.rules import catalog_codes as cc
from app.services.rules import engine as rules_engine


def test_resolve_item_basic_granularity():
    assert cc.resolve_item("1a", "QB3").kind == "qb"
    assert cc.resolve_item("1a", "QB3.2").kind == "aspect"
    assert cc.resolve_item("1a", "QB3.2.1").kind == "item"
    assert cc.resolve_item("1a", "QB3.2.1").qb_key == "QB3"
    assert cc.resolve_item("1a", "QB3.2.1").aspect_code == "QB3.2"


def test_resolve_glob_target():
    ref = cc.resolve_item("1a", "QB2.5.*")
    assert ref.qb_key == "QB2"
    assert ref.aspect_code == "QB2.5"


def test_special_aspects_aki_phkp_1a():
    assert cc.resolve_item("1a", "QB3.2").special == "aki"
    assert cc.resolve_item("1a", "QB3.3").special == "phkp"
    assert cc.resolve_item("1a", "QB3.2.3").special == "aki"


def test_1b_qb3_is_qm_hygiene_not_aerztlich():
    """1b QB3 = QM & Hygiene, NICHT die ärztlich-verordnete 1a-Welt (AK 9)."""
    ref = cc.resolve_item("1b", "QB3")
    assert ref.special == "qm_hygiene"
    ref2 = cc.resolve_item("1b", "QB3.3.1")
    assert ref2.qb_key == "QB3"
    assert ref2.special == "qm_hygiene"


def test_invalid_pruefteil_and_qb_raise():
    with pytest.raises(ValueError):
        cc.resolve_item("9x", "QB1")
    # QB4 existiert nicht in 1b → tote Code-Referenz.
    with pytest.raises(ValueError):
        cc.resolve_item("1b", "QB4.1.1")


def test_all_item_template_map_codes_resolve():
    """AK 9: jeder im item_template_map referenzierte (pruefteil, code) auflösbar."""
    for code in _MAP_1A:
        assert cc.can_resolve("1a", code), f"1a {code} nicht auflösbar"
    for code in _MAP_1B:
        assert cc.can_resolve("1b", code), f"1b {code} nicht auflösbar"


def test_all_edge_and_rule_codes_resolve():
    """AK 9: jeder in EDGES + INFERENCE_RULES referenzierte Code auflösbar."""
    for pruefteil, code in rules_engine.referenced_codes():
        assert cc.can_resolve(pruefteil, code), f"{pruefteil} {code} nicht auflösbar"


def test_referenced_templates_subset_of_registry():
    """AK 10: dokument:-Targets in EDGES ⊂ REGISTRY-IDs (keine toten Vorlagen)."""
    registry_ids = {t.id for t in REGISTRY}
    assert rules_engine.referenced_template_ids() <= registry_ids


def test_item_template_map_templates_subset_of_registry():
    """AK 10 (erweitert): alle Map-Vorlagen existieren in der REGISTRY."""
    registry_ids = {t.id for t in REGISTRY}
    for table in (_MAP_1A, _MAP_1B):
        for code, tpls in table.items():
            for tpl in tpls:
                assert tpl in registry_ids, f"tote Vorlage {tpl} ({code})"
