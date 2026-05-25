"""P2 AK 7 — staff_quali-Parität: die migrierte InferenceRule liefert für
identische Mitarbeiterstamm-Eingaben denselben Status (ok/warnung/fehlt) wie
heute staff_qualification_check.check_for_item.

Außerdem AK 6: das EDGES-Gating (AKI/pHKP) ist verhaltensgleich zu
checklist_repository.filter_tree_for_org.
"""

from __future__ import annotations

from datetime import date

import pytest

from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.services import facts_service
from app.services import staff_qualification_check as sqc
from app.services.rules.inference import STAFF_QUALI_CHECKS


# status → signal (Spiegel der Regel-Logik) zum Rückvergleich.
_STATUS_TO_SIGNAL = {"ok": "stark", "warnung": "teil", "fehlt": "offen"}


def _mk_org(db, pruefteil="1a"):
    org = Organization(name="Parity GmbH", pruefteil=pruefteil)
    db.add(org)
    db.flush()
    return org


def _add(db, org, **kw):
    db.add(StaffMember(org_id=org.id, first_name=kw.pop("first", "A"),
                       last_name=kw.pop("last", "B"), **kw))


@pytest.mark.parametrize("pruefteil,codes", [
    ("1a", ["QB5.3.1", "QB5.3.2", "QB5.3.3", "QB5.3.6"]),
    ("1b", ["QB3.3.1", "QB3.3.2", "QB3.3.3", "QB3.3.4"]),
])
def test_staff_quali_parity_status(db_session, pruefteil, codes):
    # Verschiedene Personalkonstellationen → identischer Status in beiden Pfaden.
    scenarios = [
        # leere Org (keine MA).
        [],
        # vollständige Leitung (ok-fähig) + Stellv + Betreuung + Fachkraft.
        [
            dict(functions=["leitung"], primary_qualification="PFK",
                 weiterbildung_ue=500, employment_date=date(2017, 1, 1), first="Max", last="L"),
            dict(functions=["stellv_leitung"], primary_qualification="PFK", first="Eva", last="S"),
            dict(functions=["betreuungskraft"], weiterbildung_ue=170, first="Bo", last="B"),
            dict(functions=["pflegefachkraft"], primary_qualification="PFK", first="Fi", last="F"),
        ],
        # Leitung mit zu wenig UE → warnung; Betreuungskraft mit zu wenig UE.
        [
            dict(functions=["leitung"], primary_qualification="PFK",
                 weiterbildung_ue=100, employment_date=date(2010, 1, 1), first="Tim", last="L"),
            dict(functions=["betreuungskraft"], weiterbildung_ue=50, first="Be", last="B"),
        ],
    ]
    for scenario in scenarios:
        org = _mk_org(db_session, pruefteil)
        for m in scenario:
            _add(db_session, org, **m)
        db_session.commit()

        facts = facts_service.build_facts(db_session, org.id)
        members = facts.get("staff.members", [])

        for code in codes:
            legacy = sqc.check_for_item(code, org.id, db_session)
            check = STAFF_QUALI_CHECKS[(pruefteil, code)]
            rule_status = check(members)
            assert legacy is not None
            assert rule_status == legacy["status"], (
                f"{pruefteil} {code}: Regel={rule_status} legacy={legacy['status']} "
                f"(scenario={scenario})"
            )
            assert _STATUS_TO_SIGNAL[rule_status] in ("stark", "teil", "offen")


def test_edges_gating_parity_with_filter_tree(db_session):
    """AK 6: EDGES hide_aspect (AKI/pHKP) verhält sich wie filter_tree_for_org."""
    from app.repositories import checklist_repository
    from app.services.rules.edges import EDGES, eval_predicate

    class _Aspect:
        def __init__(self, code):
            self.aspect_code = code
            self._items = []

    aspects = [_Aspect("QB3.2"), _Aspect("QB3.3"), _Aspect("QB1.1")]

    for offers_aki, offers_phkp in [(False, False), (True, False), (True, True)]:
        org = Organization(name="X", pruefteil="1a",
                           offers_aki=offers_aki, offers_phkp=offers_phkp)
        db_session.add(org)
        db_session.flush()
        facts = facts_service.build_facts(db_session, org.id)

        legacy_kept = {a.aspect_code for a in
                       checklist_repository.filter_tree_for_org(aspects, org)}

        hidden = set()
        for e in EDGES:
            if e.effect_kind != "hide_aspect" or e.pruefteil not in (None, "1a"):
                continue
            v = facts.get(e.when_fact)
            if eval_predicate(e.predicate, v, e.arg, present=facts.has(e.when_fact)):
                hidden.add(e.target)
        edges_kept = {a.aspect_code for a in aspects if a.aspect_code not in hidden}

        assert edges_kept == legacy_kept, (
            f"aki={offers_aki} phkp={offers_phkp}: edges={edges_kept} legacy={legacy_kept}"
        )
