"""P2 §6.1/§6.5 — EDGES, InferenceRules, rules_engine.evaluate."""

from __future__ import annotations

import random

from app.services.facts_service import Facts
from app.services.rules import edges as edges_mod
from app.services.rules import inference as inf
from app.services.rules.edges import FactEdge, eval_predicate
from app.services.rules.engine import Catalog, evaluate


# ── leichter Katalog-Fake (Aspekte/Items) ────────────────────────────────────

class _Item:
    def __init__(self, code):
        self.item_code = code
        self.text = code


class _Aspect:
    def __init__(self, qb, aspect_code, items, bewertungstyp="ABCD"):
        self.qb_key = qb
        self.aspect_code = aspect_code
        self.bewertungstyp = bewertungstyp
        self._items = [_Item(c) for c in items]


def _tree_1a():
    return [
        _Aspect("QB1", "QB1.3", ["QB1.3.1"]),
        _Aspect("QB2", "QB2.5", ["QB2.5.1", "QB2.5.2", "QB2.5.3"]),
        _Aspect("QB3", "QB3.2", ["QB3.2.1", "QB3.2.2"]),
        _Aspect("QB3", "QB3.3", ["QB3.3.1"]),
        _Aspect("QB5", "QB5.3", ["QB5.3.1", "QB5.3.2"], bewertungstyp="binaer"),
    ]


def _cat_1a():
    return Catalog.from_tree(_tree_1a(), "1a")


# ── eval_predicate ────────────────────────────────────────────────────────────

def test_eval_predicate_all_branches():
    assert eval_predicate("exists", None, None, present=True) is True
    assert eval_predicate("exists", None, None, present=False) is False
    assert eval_predicate("is_true", True, None, present=True) is True
    assert eval_predicate("is_false", False, None, present=True) is True
    assert eval_predicate("is_false", None, None, present=False) is True  # ungesetzt = nicht angeboten
    assert eval_predicate("eq", 5, 5, present=True) is True
    assert eval_predicate("gte", 460, 460, present=True) is True
    assert eval_predicate("gte", 100, 460, present=True) is False


# ── hide_aspect (AKI/pHKP) ────────────────────────────────────────────────────

def test_hide_aspect_when_not_offered():
    facts = Facts(org_id=1, values={"leistung.aki": False, "leistung.phkp": False})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert "QB3.2" in res.hidden_aspects
    assert "QB3.3" in res.hidden_aspects
    assert res.reason_for("QB3.2")  # Begründung gesetzt (AK 8)


def test_aspect_visible_when_offered():
    facts = Facts(org_id=1, values={"leistung.aki": True, "leistung.phkp": True})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert res.hidden_aspects == set()


# ── set_item_status:nz mit Glob ───────────────────────────────────────────────

def test_set_item_nz_glob():
    facts = Facts(org_id=1, values={"leistung.medikamentengabe": False})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert {"QB2.5.1", "QB2.5.2", "QB2.5.3"} <= res.nz_items


# ── pruefteil-Trennung (gleicher Code 1a≠1b) ──────────────────────────────────

def test_pruefteil_isolates_edges():
    # leistung.aki-Edge ist 1a-only → in 1b kein hide_aspect.
    facts = Facts(org_id=1, values={"leistung.aki": False})
    res_1b = evaluate(facts, Catalog.from_tree([], "1b"), pruefteil="1b")
    assert "QB3.2" not in res_1b.hidden_aspects


# ── staff_quali InferenceRule (ok/warnung/fehlt → stark/teil/offen) ───────────

def test_staff_quali_ok_warnung_fehlt():
    # ok: Leitung mit Quali + UE + Erfahrung.
    ok_member = {"functions": ["leitung"], "primary_qualification": "PFK",
                 "weiterbildung_ue": 500, "employment_date": "2018-01-01"}
    facts_ok = Facts(org_id=1, values={"staff.members": [ok_member]})
    res = evaluate(facts_ok, _cat_1a(), pruefteil="1a")
    assert res.signal_overrides["QB5.3.1"] == "stark"

    # warnung: Leitung, aber zu wenig UE → teil.
    warn_member = {"functions": ["leitung"], "primary_qualification": "PFK",
                   "weiterbildung_ue": 100, "employment_date": "2018-01-01"}
    facts_warn = Facts(org_id=1, values={"staff.members": [warn_member]})
    res = evaluate(facts_warn, _cat_1a(), pruefteil="1a")
    assert res.signal_overrides["QB5.3.1"] == "teil"

    # fehlt: keine Leitung → offen.
    facts_fehlt = Facts(org_id=1, values={"staff.members": []})
    res = evaluate(facts_fehlt, _cat_1a(), pruefteil="1a")
    assert res.signal_overrides["QB5.3.1"] == "offen"
    assert res.reason_for("QB5.3.1")  # Begründung (AK 8)


# ── event_nachweis ────────────────────────────────────────────────────────────

def test_event_nachweis_belegt():
    facts = Facts(org_id=1, values={"event.by_qb": {"QB1": 2}})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert "QB1.3.1" in res.belegt_items


def test_event_nachweis_none_no_belegt():
    facts = Facts(org_id=1, values={"event.by_qb": {}})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert "QB1.3.1" not in res.belegt_items


# ── doc_belegt (released vs. entwurf) ─────────────────────────────────────────

def test_doc_belegt_released_template():
    # sturzprotokoll → QB1.3.1 (1a item_template_map).
    facts = Facts(org_id=1, values={"doc.released_templates": ["sturzprotokoll"]})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert "QB1.3.1" in res.belegt_items


def test_doc_belegt_entwurf_does_not_count():
    # nur freigegebene Templates werden von P1 projiziert → leere Liste = kein Beleg.
    facts = Facts(org_id=1, values={"doc.released_templates": []})
    res = evaluate(facts, _cat_1a(), pruefteil="1a")
    assert res.belegt_items == set()


# ── Reihenfolge-Unabhängigkeit (AK 11) ────────────────────────────────────────

def test_evaluate_order_independent():
    member = {"functions": ["leitung"], "primary_qualification": "PFK",
              "weiterbildung_ue": 500, "employment_date": "2018-01-01"}
    facts = Facts(org_id=1, values={
        "staff.members": [member],
        "leistung.aki": False,
        "event.by_qb": {"QB1": 1},
    })
    baseline = evaluate(facts, _cat_1a(), pruefteil="1a")

    original_edges = list(edges_mod.EDGES)
    original_rules = list(inf.INFERENCE_RULES)
    try:
        for _ in range(5):
            shuffled_e = original_edges[:]
            shuffled_r = original_rules[:]
            random.shuffle(shuffled_e)
            random.shuffle(shuffled_r)
            edges_mod.EDGES[:] = shuffled_e
            inf.INFERENCE_RULES[:] = shuffled_r
            # engine importiert EDGES/INFERENCE_RULES als Modul-Globals — neu binden.
            import app.services.rules.engine as eng_mod
            eng_mod.EDGES = shuffled_e
            eng_mod.INFERENCE_RULES = shuffled_r
            res = evaluate(facts, _cat_1a(), pruefteil="1a")
            assert res.signal_overrides == baseline.signal_overrides
            assert res.hidden_aspects == baseline.hidden_aspects
            assert res.belegt_items == baseline.belegt_items
    finally:
        edges_mod.EDGES[:] = original_edges
        inf.INFERENCE_RULES[:] = original_rules
        import app.services.rules.engine as eng_mod
        eng_mod.EDGES = original_edges
        eng_mod.INFERENCE_RULES = original_rules


# ── Konfliktlösung: strengstes Signal gewinnt ─────────────────────────────────

def test_conflict_strictest_signal_wins(monkeypatch):
    from app.services.rules.inference import Derivation, InferenceRule
    import app.services.rules.engine as eng_mod

    r1 = InferenceRule("t.stark", "staff_quali", ("QB5.3.1",), "1a",
                       lambda f, c: [Derivation("signal", "QB5.3.1", "stark", "x", "t.stark")])
    r2 = InferenceRule("t.offen", "staff_quali", ("QB5.3.1",), "1a",
                       lambda f, c: [Derivation("signal", "QB5.3.1", "offen", "y", "t.offen")])
    monkeypatch.setattr(eng_mod, "INFERENCE_RULES", [r1, r2])
    res = evaluate(Facts(org_id=1), _cat_1a(), pruefteil="1a")
    assert res.signal_overrides["QB5.3.1"] == "offen"  # strengstes gewinnt
