"""Reine Unit-Tests für compute_scores() — kein HTTP, kein DB.

Baut synthetische catalog_tree-Objekte via SimpleNamespace.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.services.readiness_service import compute_scores


def _make_item(item_id: int, item_code: str = "X") -> SimpleNamespace:
    return SimpleNamespace(id=item_id, item_code=item_code)


def _make_aspect(qb_key: str, items: list) -> SimpleNamespace:
    aspect = SimpleNamespace(qb_key=qb_key)
    aspect._items = items
    return aspect


def test_all_erfuellt_gives_1_0_gruen():
    """Alle Items erfüllt → Score 1.0, Ampel gruen."""
    items = [_make_item(1), _make_item(2), _make_item(3)]
    tree = [_make_aspect("QB1", items)]
    answers = {1: "erfuellt", 2: "erfuellt", 3: "erfuellt"}

    result = compute_scores(tree, answers)

    assert result["overall_score"] == 1.0
    assert result["overall_ampel"] == "gruen"
    assert result["qb_scores"]["QB1"]["score"] == 1.0
    assert result["qb_scores"]["QB1"]["ampel"] == "gruen"


def test_all_offen_gives_0_0_rot():
    """Alle Items offen → Score 0.0, Ampel rot."""
    items = [_make_item(1), _make_item(2)]
    tree = [_make_aspect("QB1", items)]
    answers = {1: "offen", 2: "offen"}

    result = compute_scores(tree, answers)

    assert result["overall_score"] == 0.0
    assert result["overall_ampel"] == "rot"


def test_mixed_scores():
    """Mix: erfuellt=1.0, teilweise=0.5, offen=0.0 → korrekte QB-Scores."""
    items = [_make_item(1), _make_item(2), _make_item(3), _make_item(4)]
    tree = [_make_aspect("QB1", items)]
    # 2 erfuellt (2.0), 1 teilweise (0.5), 1 offen (0.0) → sum=2.5/4=0.625
    answers = {1: "erfuellt", 2: "erfuellt", 3: "teilweise", 4: "offen"}

    result = compute_scores(tree, answers)

    assert result["qb_scores"]["QB1"]["score"] == pytest.approx(0.625, abs=0.001)
    assert result["qb_scores"]["QB1"]["ampel"] == "gelb"


def test_nicht_zutreffend_excluded_from_denominator():
    """nicht_zutreffend-Items kommen NICHT in den Zähler/Nenner."""
    # 2 erfuellt + 2 nicht_zutreffend → score = 2/2 = 1.0
    items = [_make_item(1), _make_item(2), _make_item(3), _make_item(4)]
    tree = [_make_aspect("QB1", items)]
    answers = {
        1: "erfuellt",
        2: "erfuellt",
        3: "nicht_zutreffend",
        4: "nicht_zutreffend",
    }

    result = compute_scores(tree, answers)

    assert result["qb_scores"]["QB1"]["score"] == 1.0
    assert result["qb_scores"]["QB1"]["items_excluded"] == 2
    assert result["total_excluded"] == 2


def test_unanswered_counts_as_offen():
    """Items ohne Antwort zählen als offen (0.0) und SIND im Nenner."""
    items = [_make_item(1), _make_item(2)]
    tree = [_make_aspect("QB1", items)]
    # Nur Item 1 beantwortet (erfuellt), Item 2 nicht beantwortet → 1.0/2=0.5
    answers = {1: "erfuellt"}

    result = compute_scores(tree, answers)

    assert result["qb_scores"]["QB1"]["score"] == pytest.approx(0.5, abs=0.001)
    # Item 2 ist nicht in answers_map, also nicht "answered"
    assert result["qb_scores"]["QB1"]["items_answered"] == 1


def test_all_nicht_zutreffend_gives_na():
    """Wenn alle Items eines QB nicht_zutreffend → Ampel n/a, Score None."""
    items = [_make_item(1), _make_item(2)]
    tree = [_make_aspect("QB2", items)]
    answers = {1: "nicht_zutreffend", 2: "nicht_zutreffend"}

    result = compute_scores(tree, answers)

    assert result["qb_scores"]["QB2"]["score"] is None
    assert result["qb_scores"]["QB2"]["ampel"] == "n/a"


def test_multi_qb_overall_item_weighted():
    """Gesamt-Score ist item-gewichtet über alle QBs."""
    # QB1: 2 Items alle erfuellt → Beitrag 2.0 / 2
    # QB2: 4 Items alle offen → Beitrag 0.0 / 4
    # Gesamt: 2.0 / 6 ≈ 0.3333
    items_qb1 = [_make_item(1), _make_item(2)]
    items_qb2 = [_make_item(3), _make_item(4), _make_item(5), _make_item(6)]
    tree = [
        _make_aspect("QB1", items_qb1),
        _make_aspect("QB2", items_qb2),
    ]
    answers = {
        1: "erfuellt",
        2: "erfuellt",
        3: "offen",
        4: "offen",
        5: "offen",
        6: "offen",
    }

    result = compute_scores(tree, answers)

    assert result["overall_score"] == pytest.approx(2.0 / 6, abs=0.001)
    assert result["total_items"] == 6


def test_all_items_na_gives_na_overall():
    """Alle Items nicht_zutreffend → overall n/a."""
    items = [_make_item(1)]
    tree = [_make_aspect("QB1", items)]
    answers = {1: "nicht_zutreffend"}

    result = compute_scores(tree, answers)

    assert result["overall_score"] is None
    assert result["overall_ampel"] == "n/a"


def test_green_threshold():
    """Score >= 0.85 → gruen."""
    items = [_make_item(i) for i in range(1, 21)]  # 20 Items
    tree = [_make_aspect("QB1", items)]
    # 17 erfuellt + 3 offen = 17/20 = 0.85
    answers = {i: "erfuellt" for i in range(1, 18)}
    for i in range(18, 21):
        answers[i] = "offen"

    result = compute_scores(tree, answers)

    assert result["qb_scores"]["QB1"]["score"] == pytest.approx(0.85, abs=0.001)
    assert result["qb_scores"]["QB1"]["ampel"] == "gruen"


def test_yellow_threshold():
    """Score >= 0.6 aber < 0.85 → gelb."""
    items = [_make_item(i) for i in range(1, 11)]  # 10 Items
    tree = [_make_aspect("QB1", items)]
    # 6 erfuellt + 4 offen = 6/10 = 0.6 → gelb
    answers = {i: "erfuellt" for i in range(1, 7)}
    for i in range(7, 11):
        answers[i] = "offen"

    result = compute_scores(tree, answers)

    assert result["qb_scores"]["QB1"]["score"] == pytest.approx(0.6, abs=0.001)
    assert result["qb_scores"]["QB1"]["ampel"] == "gelb"


def test_empty_catalog():
    """Leerer Katalog → overall None, n/a."""
    result = compute_scores([], {})
    assert result["overall_score"] is None
    assert result["overall_ampel"] == "n/a"
    assert result["total_items"] == 0
