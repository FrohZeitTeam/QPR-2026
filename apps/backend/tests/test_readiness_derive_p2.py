"""P2 §6.4/§6.7 — item_signal, derive (Katalog-Form), build_action_plan.

Inklusive Parity gegen readiness_service.compute_scores (AK 3) für reine
Legacy-Assessments und Falsch-grün-Garantien (freitext nie Lücke, D=severe).
"""

from __future__ import annotations

from app.services import readiness_engine as eng
from app.services import readiness_service as svc
from app.services.facts_service import Facts
from app.services.rules.engine import Catalog, RuleResult


# ── Katalog-Fake ──────────────────────────────────────────────────────────────

class _Item:
    _next = 1

    def __init__(self, code, text=None):
        self.item_code = code
        self.text = text or code
        self.id = _Item._next
        _Item._next += 1


class _Aspect:
    def __init__(self, qb, aspect_code, items, bewertungstyp="ABCD"):
        self.qb_key = qb
        self.aspect_code = aspect_code
        self.aspect_title = aspect_code
        self.bewertungstyp = bewertungstyp
        self._items = [_Item(c) if isinstance(c, str) else c for c in items]


# ── item_signal ───────────────────────────────────────────────────────────────

def test_item_signal_priority_rule_override_wins():
    rr = RuleResult(pruefteil="1a", signal_overrides={"QB5.3.1": "offen"})
    sig = eng.item_signal("QB5.3.1", "QB5", intake_answers=None,
                          legacy_status="A", scorable=True, rule_result=rr)
    assert sig.signal == "offen"  # Regel schlägt Legacy "A"


def test_item_signal_nz_override():
    rr = RuleResult(pruefteil="1a", nz_items={"QB2.5.1"})
    sig = eng.item_signal("QB2.5.1", "QB2", intake_answers=None,
                          legacy_status="D", scorable=True, rule_result=rr)
    assert sig.signal == "nz" and sig.scorable is False  # nz schlägt sogar D


def test_item_signal_legacy_fallback_and_severe():
    sig = eng.item_signal("QB1.1.1", "QB1", intake_answers=None,
                          legacy_status="D", scorable=True, rule_result=None)
    assert sig.signal == "offen" and sig.severe is True


def test_item_signal_unanswered_is_neutral_for_ampel():
    # #32/AK 3: unbeantwortet ist KEINE Lücke für die Ampel → nz (neutral).
    sig = eng.item_signal("QB1.1.1", "QB1", intake_answers=None,
                          legacy_status=None, scorable=True)
    assert sig.signal == "nz"
    assert sig.is_gap is False


def test_item_signal_freetext_never_gap():
    sig = eng.item_signal("QB4.1.1", "QB4", intake_answers=None,
                          legacy_status=None, scorable=False)
    assert sig.signal == "nz" and sig.is_gap is False


def test_item_signal_intake_aggregation():
    ans = [eng.IntakeQuestionAnswer("k", "multi", ("stark", "offen"))]
    sig = eng.item_signal("QB1.1.1", "QB1", intake_answers=ans,
                          legacy_status=None, scorable=True)
    assert sig.signal == "offen"  # strengstes


def test_item_signal_freetext_struct():
    a_teil = [eng.IntakeQuestionAnswer("k", "freetext_struct", (), freetext_present=True)]
    assert eng.item_signal("QB1.1.1", "QB1", intake_answers=a_teil,
                           legacy_status=None, scorable=True).signal == "teil"
    a_stark = [eng.IntakeQuestionAnswer("k", "freetext_struct", ("stark",), freetext_present=True)]
    assert eng.item_signal("QB1.1.1", "QB1", intake_answers=a_stark,
                           legacy_status=None, scorable=True).signal == "stark"
    a_offen = [eng.IntakeQuestionAnswer("k", "freetext_struct", (), freetext_present=False)]
    assert eng.item_signal("QB1.1.1", "QB1", intake_answers=a_offen,
                           legacy_status=None, scorable=True).signal == "offen"


def test_item_signal_belegt_elevates():
    rr = RuleResult(pruefteil="1a", belegt_items={"QB1.3.1"})
    sig = eng.item_signal("QB1.3.1", "QB1", intake_answers=None,
                          legacy_status="B", scorable=True, rule_result=rr)
    assert sig.signal == "stark"  # belegt hebt teil → erledigt


# ── derive (Katalog-Form) + Stränge ───────────────────────────────────────────

def test_derive_catalog_form_strang_isolation():
    tree = [
        _Aspect("QB1", "QB1.1", ["QB1.1.1"]),               # ergebnis
        _Aspect("QB4", "QB4.1", ["QB4.1.1"], "freitext"),   # schutz (nicht bewertbar)
        _Aspect("QB5", "QB5.1", ["QB5.1.1"], "binaer"),     # qm
    ]
    legacy = {tree[0]._items[0].id: "D",     # Ergebnis → rot+severe
              tree[2]._items[0].id: "ja"}     # QM → grün
    facts = Facts(org_id=1, values={"leistung.aki": True, "leistung.phkp": True})
    res = eng.derive(tree, facts, {}, legacy, pruefteil="1a")
    straenge = res.readiness["straenge"]
    assert straenge["ergebnis"] == "rot"
    assert straenge["qm"] == "gruen"
    # QM-grün rettet NICHT die Ergebnis-Ampel.
    assert res.readiness["gesamt"]["ampel"] == "rot"


def test_derive_qb4_never_in_plan():
    tree = [_Aspect("QB4", "QB4.1", ["QB4.1.1"], "freitext")]
    facts = Facts(org_id=1)
    plan = eng.build_action_plan(tree, facts, {}, {}, pruefteil="1a")
    assert plan.total_todos == 0
    assert plan.todos_by_qb == {}


def test_build_action_plan_severe_prio0_and_reason():
    tree = [_Aspect("QB1", "QB1.1", ["QB1.1.1", "QB1.1.2"])]
    legacy = {tree[0]._items[0].id: "D", tree[0]._items[1].id: "C"}
    facts = Facts(org_id=1)
    plan = eng.build_action_plan(tree, facts, {}, legacy, pruefteil="1a")
    todos = plan.todos_by_qb["QB1"]
    assert todos[0].prioritaet == 0 and todos[0].severe is True
    assert todos[0].warum  # nicht leer (AK 8)


def test_build_action_plan_belegt_removes_todo():
    tree = [_Aspect("QB1", "QB1.3", ["QB1.3.1"])]
    # Item unbeantwortet → normalerweise offen-To-do; mit Beleg → Stärke statt To-do.
    facts = Facts(org_id=1, values={"doc.released_templates": ["sturzprotokoll"]})
    plan = eng.build_action_plan(tree, facts, {}, {}, pruefteil="1a")
    assert plan.total_todos == 0
    assert any(s.item_code == "QB1.3.1" for s in plan.staerken)


def test_build_action_plan_template_fallback():
    tree = [_Aspect("QB1", "QB1.2", ["QB1.2.1"])]
    facts = Facts(org_id=1)
    plan = eng.build_action_plan(tree, facts, {}, {tree[0]._items[0].id: "C"}, pruefteil="1a")
    todo = plan.todos_by_qb["QB1"][0]
    # QB1.2.1 → risikoassessment_bogen (item_template_map 1a).
    assert todo.aktion == ("dokument", "risikoassessment_bogen")


# ── AKI/pHKP-Gating Parity gegen filter_tree_for_org (AK 6) ───────────────────

def test_aki_phkp_gating_hides_aspects():
    tree = [
        _Aspect("QB3", "QB3.2", ["QB3.2.1"]),
        _Aspect("QB3", "QB3.3", ["QB3.3.1"]),
        _Aspect("QB1", "QB1.1", ["QB1.1.1"]),
    ]
    facts = Facts(org_id=1, values={"leistung.aki": False, "leistung.phkp": False})
    res = eng.derive(tree, facts, {}, {}, pruefteil="1a")
    # QB3-Aspekte ausgeblendet → QB3 erscheint nicht in der QB-Struktur.
    assert "QB3" not in res.readiness["qb"]
    assert "QB1" in res.readiness["qb"]


# ── Legacy-Parity gegen compute_scores (AK 3) ─────────────────────────────────

def test_legacy_parity_qb_ampel_matches_compute_scores():
    """derive() (Katalog-Form, reine Legacy) liefert dieselben QB-Ampeln wie
    readiness_service.compute_scores für dieselben Antworten (AK 3)."""
    tree = [
        _Aspect("QB1", "QB1.1", ["QB1.1.1", "QB1.1.2"]),            # ABCD
        _Aspect("QB5", "QB5.1", ["QB5.1.1", "QB5.1.2"], "binaer"),  # binär
        _Aspect("QB4", "QB4.1", ["QB4.1.1"], "freitext"),           # freitext
    ]
    items = [it for asp in tree for it in asp._items]
    cases = [
        {items[0].id: "A", items[1].id: "B", items[2].id: "ja", items[3].id: "nein"},
        {items[0].id: "A", items[1].id: "A"},  # QB1 grün, QB5 grau (unbeantwortet)
        {items[0].id: "D"},                     # QB1 rot
        {},                                     # alles unbeantwortet → grau
    ]
    facts = Facts(org_id=1, values={"leistung.aki": True, "leistung.phkp": True})
    for answers in cases:
        scores = svc.compute_scores(tree, answers)
        res = eng.derive(tree, facts, {}, answers, pruefteil="1a")
        for qb, sc in scores["qb_scores"].items():
            assert res.qb_ampeln[qb] == sc["ampel"], (
                f"Ampel-Divergenz {qb}: derive={res.qb_ampeln[qb]} compute={sc['ampel']} "
                f"(answers={answers})"
            )
        # overall-Ampel ebenfalls deckungsgleich.
        assert res.overall_ampel == scores["overall_ampel"]
