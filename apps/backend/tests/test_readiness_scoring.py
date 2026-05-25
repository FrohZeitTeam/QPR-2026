"""Reine Unit-Tests für compute_scores() — kein HTTP, kein DB.

QPR-Feinschliff (Welle 2): typ-bewusste Bewertung (A/B/C/D, binär, Freitext)
statt des alten gewichteten Ampel-Modells.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.services.readiness_service import compute_scores


def _item(item_id: int) -> SimpleNamespace:
    return SimpleNamespace(id=item_id, item_code=f"I{item_id}")


def _aspect(qb_key: str, items: list, bewertungstyp: str = "ABCD") -> SimpleNamespace:
    return SimpleNamespace(qb_key=qb_key, bewertungstyp=bewertungstyp, _items=items)


# ── A/B/C/D ──────────────────────────────────────────────────────────────────

def test_all_A_gruen_vollstaendig():
    tree = [_aspect("QB1", [_item(1), _item(2)])]
    res = compute_scores(tree, {1: "A", 2: "A"})
    qb = res["qb_scores"]["QB1"]
    assert qb["bewertungstyp"] == "ABCD"
    assert qb["worst"] == "A"
    assert qb["vollstaendig"] is True
    assert qb["ampel"] == "gruen"
    assert qb["score"] == 1.0
    assert qb["counts"]["A"] == 2


def test_worst_case_C_is_rot_and_gap_relevant():
    tree = [_aspect("QB1", [_item(1), _item(2), _item(3)])]
    res = compute_scores(tree, {1: "A", 2: "C", 3: "A"})
    qb = res["qb_scores"]["QB1"]
    assert qb["worst"] == "C"
    assert qb["ampel"] == "rot"
    assert qb["counts"] == {"A": 2, "C": 1}


def test_worst_case_D_dominates():
    tree = [_aspect("QB1", [_item(1), _item(2)])]
    res = compute_scores(tree, {1: "D", 2: "C"})
    assert res["qb_scores"]["QB1"]["worst"] == "D"
    assert res["qb_scores"]["QB1"]["ampel"] == "rot"


def test_only_B_is_gelb():
    tree = [_aspect("QB1", [_item(1), _item(2)])]
    res = compute_scores(tree, {1: "A", 2: "B"})
    assert res["qb_scores"]["QB1"]["worst"] == "B"
    assert res["qb_scores"]["QB1"]["ampel"] == "gelb"


def test_incomplete_does_not_force_gelb():
    """Unbeantwortet ist KEINE Lücke für die Ampel (kanonisch zu readiness_engine):
    die Ampel spiegelt beantwortete Items, Vollständigkeit zeigt der Bearbeitungsstand."""
    tree = [_aspect("QB1", [_item(1), _item(2)])]
    res = compute_scores(tree, {1: "A"})  # item 2 unbeantwortet
    qb = res["qb_scores"]["QB1"]
    assert qb["vollstaendig"] is False     # unvollständig …
    assert qb["counts"]["offen"] == 1      # … 1 offen gezählt …
    assert qb["ampel"] == "gruen"          # … aber Ampel = beantwortetes A → grün (nicht gelb)


def test_nothing_answered_is_neutral_not_gelb():
    """Ein unberührter QB ist neutral (grau), NICHT gelb — behebt die
    Plan↔Dashboard↔Report-Divergenz (Audit/R9-4). "grau" harmonisiert
    mit readiness_engine.qb_ampel() (#32 QB-Divergenz-Fix; war "n/a")."""
    tree = [_aspect("QB1", [_item(1), _item(2)])]
    res = compute_scores(tree, {})  # nichts beantwortet
    assert res["qb_scores"]["QB1"]["ampel"] == "grau"


def test_score_is_processing_progress_not_quality():
    """Vertrag (#2/K2): score = Bearbeitungsstand, NICHT Qualität — und unabhängig
    von der Ampel. Ein vollständig beantworteter QB mit lauter C ist score==1.0
    UND ampel=='rot'. Dieser Test hält die Entscheidung fest: NICHT zu einer
    gewichteten Note umbauen (sonst würde 1.0 fälschlich „gut" suggerieren)."""
    tree = [_aspect("QB1", [_item(1), _item(2)])]
    res = compute_scores(tree, {1: "C", 2: "C"})  # alles beantwortet, alles C
    qb = res["qb_scores"]["QB1"]
    assert qb["score"] == 1.0          # Bearbeitungsstand = 100 % …
    assert qb["worst"] == "C"
    assert qb["ampel"] == "rot"        # … aber qualitativ Handlungsbedarf
    assert res["overall_score"] == 1.0
    assert res["overall_ampel"] == "rot"


def test_entfaellt_excluded_from_assessable():
    tree = [_aspect("QB1", [_item(1), _item(2), _item(3)])]
    res = compute_scores(tree, {1: "A", 2: "entfaellt", 3: "entfaellt"})
    qb = res["qb_scores"]["QB1"]
    assert qb["items_excluded"] == 2
    assert qb["score"] == 1.0  # 1 von 1 bewertbaren beantwortet
    assert qb["worst"] == "A"


def test_legacy_status_mapped_to_abcd():
    """Alt-Assessments (erfuellt/teilweise/nicht_zutreffend) bleiben darstellbar."""
    tree = [_aspect("QB1", [_item(1), _item(2), _item(3)])]
    res = compute_scores(tree, {1: "erfuellt", 2: "teilweise", 3: "nicht_zutreffend"})
    qb = res["qb_scores"]["QB1"]
    assert qb["counts"].get("A") == 1
    assert qb["counts"].get("B") == 1
    assert qb["items_excluded"] == 1  # nicht_zutreffend → entfaellt
    assert qb["worst"] == "B"


# ── binär ────────────────────────────────────────────────────────────────────

def test_binaer_all_ja_gruen():
    tree = [_aspect("QB5", [_item(1), _item(2)], bewertungstyp="binaer")]
    res = compute_scores(tree, {1: "ja", 2: "ja"})
    qb = res["qb_scores"]["QB5"]
    assert qb["bewertungstyp"] == "binaer"
    assert qb["alle_ja"] is True
    assert qb["ampel"] == "gruen"


def test_binaer_one_nein_rot():
    tree = [_aspect("QB5", [_item(1), _item(2)], bewertungstyp="binaer")]
    res = compute_scores(tree, {1: "ja", 2: "nein"})
    qb = res["qb_scores"]["QB5"]
    assert qb["alle_ja"] is False
    assert qb["worst"] == "nein"
    assert qb["ampel"] == "rot"


def test_binaer_tnz_excluded():
    tree = [_aspect("QB5", [_item(1), _item(2)], bewertungstyp="binaer")]
    res = compute_scores(tree, {1: "ja", 2: "tnz"})
    assert res["qb_scores"]["QB5"]["items_excluded"] == 1
    assert res["qb_scores"]["QB5"]["alle_ja"] is True


# ── Freitext (QB4/1a, QB2/1b) ────────────────────────────────────────────────

def test_freitext_no_score():
    tree = [_aspect("QB4", [_item(1), _item(2)], bewertungstyp="freitext")]
    res = compute_scores(tree, {1: "offen", 2: "offen"})
    qb = res["qb_scores"]["QB4"]
    assert qb["bewertungstyp"] == "freitext"
    assert qb["score"] is None
    # "grau" statt "n/a" — harmonisiert mit readiness_engine.qb_ampel() (#32)
    assert qb["ampel"] == "grau"


# ── Gesamt ───────────────────────────────────────────────────────────────────

def test_overall_progress_and_worst_ampel():
    tree = [
        _aspect("QB1", [_item(1), _item(2)]),
        _aspect("QB5", [_item(3), _item(4)], bewertungstyp="binaer"),
    ]
    res = compute_scores(tree, {1: "A", 2: "A", 3: "ja", 4: "nein"})
    # 4 bewertbar, 4 beantwortet → Fortschritt 1.0
    assert res["overall_score"] == 1.0
    # QB5 hat ein nein → overall rot
    assert res["overall_ampel"] == "rot"
    assert res["total_items"] == 4


def test_empty_catalog():
    res = compute_scores([], {})
    assert res["overall_score"] is None
    # "grau" statt "n/a" — harmonisiert mit readiness_engine.qb_ampel() (#32)
    assert res["overall_ampel"] == "grau"
    assert res["total_items"] == 0


# ── #32 QB-Ampel-Divergenz: grau statt n/a (kanonisch zu engine) ─────────────

def test_ampel_uses_grau_not_na_for_unanswered():
    """compute_scores liefert 'grau' (nicht 'n/a') für unbeantwortete QBs — #32."""
    tree = [_aspect("QB1", [_item(1)])]
    res = compute_scores(tree, {})
    assert res["qb_scores"]["QB1"]["ampel"] == "grau"
    assert res["overall_ampel"] == "grau"


def test_binaer_unanswered_is_grau():
    """Unberührter binärer QB → grau (nicht n/a) — #32."""
    tree = [_aspect("QB5", [_item(1)], bewertungstyp="binaer")]
    res = compute_scores(tree, {})
    assert res["qb_scores"]["QB5"]["ampel"] == "grau"


def test_freitext_is_always_grau():
    """Freitext-QB hat keine Bewertung → immer grau (#32)."""
    tree = [_aspect("QB4", [_item(1)], bewertungstyp="freitext")]
    res = compute_scores(tree, {1: "offen"})
    assert res["qb_scores"]["QB4"]["ampel"] == "grau"


# ── #71 overall_ampel_reason ──────────────────────────────────────────────────

def test_overall_ampel_reason_rot_nennt_qb():
    """overall_ampel_reason nennt den schlimmsten QB wenn rot (#71)."""
    tree = [_aspect("QB1", [_item(1)])]
    res = compute_scores(tree, {1: "C"})
    assert res["overall_ampel"] == "rot"
    reason = res.get("overall_ampel_reason", "")
    assert reason  # nicht leer
    assert "QB1" in reason  # nennt den schlechten QB


def test_overall_ampel_reason_gruen():
    """overall_ampel_reason bei grün: positve Meldung (#71)."""
    tree = [_aspect("QB1", [_item(1)])]
    res = compute_scores(tree, {1: "A"})
    assert res["overall_ampel"] == "gruen"
    assert "bereit" in res.get("overall_ampel_reason", "").lower()


def test_overall_ampel_reason_grau_empty_catalog():
    """overall_ampel_reason bei leerem Katalog (#71)."""
    res = compute_scores([], {})
    assert res.get("overall_ampel_reason")  # vorhanden und nicht leer
