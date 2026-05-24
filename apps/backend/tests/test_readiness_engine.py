"""Unit-Tests für readiness_engine (Redesign AP1, reine Signal-Schicht)."""

from __future__ import annotations

from app.services import readiness_engine as eng


# ── legacy_to_signal ─────────────────────────────────────────────────────────

def test_legacy_scorable_mapping():
    assert eng.legacy_to_signal("A") == eng.STARK
    assert eng.legacy_to_signal("ja") == eng.STARK
    assert eng.legacy_to_signal("erfuellt") == eng.STARK
    assert eng.legacy_to_signal("B") == eng.TEIL
    assert eng.legacy_to_signal("teilweise") == eng.TEIL
    assert eng.legacy_to_signal("C") == eng.OFFEN
    assert eng.legacy_to_signal("D") == eng.OFFEN
    assert eng.legacy_to_signal("nein") == eng.OFFEN
    assert eng.legacy_to_signal("entfaellt") == eng.NZ
    assert eng.legacy_to_signal("tnz") == eng.NZ


def test_legacy_unanswered_depends_on_scorable():
    # bewertbar + unbeantwortet → echte Lücke
    assert eng.legacy_to_signal(None, scorable=True) == eng.OFFEN
    # nicht bewertbar (QB4) + unbeantwortet → neutral, KEINE Lücke
    assert eng.legacy_to_signal(None, scorable=False) == eng.NZ


def test_non_scorable_always_nz():
    # QB4 (beschreibend): selbst eine "erfuellt"-Antwort ergibt keine Wertung
    assert eng.legacy_to_signal("erfuellt", scorable=False) == eng.NZ
    assert eng.legacy_to_signal("C", scorable=False) == eng.NZ


def test_is_severe_only_for_D():
    assert eng.is_severe_legacy("D") is True
    assert eng.is_severe_legacy("C") is False
    assert eng.is_severe_legacy(None) is False


# ── aggregate_signals ────────────────────────────────────────────────────────

def test_aggregate_strictest_wins():
    assert eng.aggregate_signals([eng.STARK, eng.TEIL, eng.OFFEN]) == eng.OFFEN
    assert eng.aggregate_signals([eng.STARK, eng.TEIL]) == eng.TEIL
    assert eng.aggregate_signals([eng.STARK, eng.STARK]) == eng.STARK


def test_aggregate_nz_skipped_unless_only_nz():
    assert eng.aggregate_signals([eng.NZ, eng.STARK]) == eng.STARK
    assert eng.aggregate_signals([eng.NZ]) == eng.NZ
    assert eng.aggregate_signals([]) == eng.NZ


# ── ItemReadiness.is_gap ─────────────────────────────────────────────────────

def test_is_gap_rules():
    assert eng.ItemReadiness(signal=eng.OFFEN, scorable=True).is_gap is True
    assert eng.ItemReadiness(signal=eng.OFFEN, scorable=False).is_gap is False  # QB4 nie Lücke
    assert eng.ItemReadiness(signal=eng.TEIL, scorable=True).is_gap is False
    assert eng.ItemReadiness(signal=eng.NZ, scorable=True).is_gap is False


def test_item_from_legacy_d_is_severe():
    it = eng.item_from_legacy("D", scorable=True)
    assert it.signal == eng.OFFEN and it.severe is True and it.is_gap is True


def test_item_from_legacy_qb4_neutral():
    it = eng.item_from_legacy(None, scorable=False)
    assert it.signal == eng.NZ and it.severe is False and it.is_gap is False


def test_item_from_options():
    assert eng.item_from_options([eng.STARK, eng.OFFEN], scorable=True).signal == eng.OFFEN
    # nicht bewertbar → neutral, egal welche Optionen
    assert eng.item_from_options([eng.OFFEN], scorable=False).signal == eng.NZ


# ── qb_ampel ─────────────────────────────────────────────────────────────────

def test_qb_ampel_worst_wins():
    items = [
        eng.ItemReadiness(signal=eng.STARK),
        eng.ItemReadiness(signal=eng.TEIL),
        eng.ItemReadiness(signal=eng.OFFEN),
    ]
    assert eng.qb_ampel(items) == "rot"


def test_qb_ampel_all_strong_green():
    assert eng.qb_ampel([eng.ItemReadiness(signal=eng.STARK)]) == "gruen"


def test_qb_ampel_qb4_all_nonscorable_is_grau():
    # QB4: alle Items nicht-bewertbar → grau (keine Note, keine Lücke)
    items = [eng.ItemReadiness(signal=eng.NZ, scorable=False) for _ in range(3)]
    assert eng.qb_ampel(items) == "grau"
