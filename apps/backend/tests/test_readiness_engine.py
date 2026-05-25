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


# ── derive: Stärken + Maßnahmenplan ──────────────────────────────────────────

def _di(code, qb, signal, *, severe=False, scorable=True, actions=()):
    return eng.DerivedItem(
        item_code=code, qb_key=qb,
        readiness=eng.ItemReadiness(signal=signal, severe=severe, scorable=scorable),
        actions=actions,
    )


def test_derive_staerken_und_massnahmen():
    vorlage = (eng.ItemAction("dokument", "risikoassessment_bogen"),)
    items = [
        _di("QB1.1.1", "QB1", eng.STARK),
        _di("QB1.2.1", "QB1", eng.OFFEN, actions=vorlage),
        _di("QB1.2.2", "QB1", eng.OFFEN, severe=True),   # D → Priorität 0
        _di("QB5.1.1", "QB5", eng.TEIL),
        _di("QB4.1.1", "QB4", eng.NZ, scorable=False),    # QB4 zählt nicht
    ]
    res = eng.derive(items)
    # Stärke ausgewiesen — als StaerkeItem mit item_code, qb_key, text (#37)
    assert len(res.staerken) == 1
    assert res.staerken[0].item_code == "QB1.1.1"
    assert res.staerken[0].qb_key == "QB1"
    # QB-Ampeln
    assert res.qb_ampeln["QB1"] == "rot"
    assert res.qb_ampeln["QB5"] == "gelb"
    assert res.qb_ampeln["QB4"] == "grau"
    assert res.overall_ampel == "rot"
    # overall_ampel_reason: Erklärung vorhanden (#71)
    assert "QB1" in res.overall_ampel_reason
    assert res.overall_ampel_reason  # nicht leer
    # Maßnahmen: severe (D) zuerst, dann offen, dann teil; QB4 nicht enthalten
    codes = [m.item_code for m in res.massnahmen]
    assert codes == ["QB1.2.2", "QB1.2.1", "QB5.1.1"]
    assert res.massnahmen[0].prioritaet == 0
    # Aktion durchgereicht
    assert res.massnahmen[1].actions == vorlage


def test_derive_alles_stark_gruen_keine_massnahmen():
    res = eng.derive([_di("QB1.1.1", "QB1", eng.STARK), _di("QB1.1.2", "QB1", eng.STARK)])
    assert res.overall_ampel == "gruen"
    assert res.massnahmen == []
    assert len(res.staerken) == 2
    # Stärken sind jetzt StaerkeItem-Objekte (#37)
    assert res.staerken[0].item_code == "QB1.1.1"
    assert res.staerken[1].item_code == "QB1.1.2"


# ── #37 StaerkeItem + #71 overall_ampel_reason ───────────────────────────────

def test_staerke_item_hat_text_und_qb():
    """StaerkeItem liefert item_code, qb_key UND text (#37)."""
    items = [_di("QB1.1.1", "QB1", eng.STARK)]
    # DerivedItem mit Text-Feldsatz
    di = eng.DerivedItem(
        item_code="QB1.1.1", qb_key="QB1",
        readiness=eng.ItemReadiness(signal=eng.STARK),
        text="Individuelle Maßnahmenplanung vorhanden",
    )
    res = eng.derive([di])
    assert len(res.staerken) == 1
    s = res.staerken[0]
    assert s.item_code == "QB1.1.1"
    assert s.qb_key == "QB1"
    assert s.text == "Individuelle Maßnahmenplanung vorhanden"


def test_overall_ampel_reason_rot_nennt_qb():
    """overall_ampel_reason nennt den treibenden QB (reason für Ampel) (#71)."""
    items = [
        _di("QB1.1.1", "QB1", eng.OFFEN),
        _di("QB5.1.1", "QB5", eng.STARK),
    ]
    res = eng.derive(items)
    assert res.overall_ampel == "rot"
    assert "QB1" in res.overall_ampel_reason


def test_overall_ampel_reason_gruen():
    """Grüne Ampel → passendes Reason-Feld (#71)."""
    res = eng.derive([_di("QB1.1.1", "QB1", eng.STARK)])
    assert res.overall_ampel == "gruen"
    assert res.overall_ampel_reason  # nicht leer


def test_overall_ampel_reason_grau_leer():
    """Kein Item bewertbar → grau + Reason-Text (#71)."""
    res = eng.derive([_di("QB4.1.1", "QB4", eng.NZ, scorable=False)])
    assert res.overall_ampel == "grau"
    assert res.overall_ampel_reason  # nicht leer


# ── signal_to_legacy_status (write-through-Brücke, für künftigen Cutover) ──────

def test_signal_to_legacy_abcd():
    assert eng.signal_to_legacy_status(eng.STARK, "ABCD") == "A"
    assert eng.signal_to_legacy_status(eng.TEIL, "ABCD") == "B"
    assert eng.signal_to_legacy_status(eng.OFFEN, "ABCD") == "C"
    assert eng.signal_to_legacy_status(eng.NZ, "ABCD") == "entfaellt"


def test_signal_to_legacy_binaer_konservativ():
    # binär kennt kein teilweise → teil & offen werten beide als nein (nicht „ja").
    assert eng.signal_to_legacy_status(eng.STARK, "binaer") == "ja"
    assert eng.signal_to_legacy_status(eng.TEIL, "binaer") == "nein"
    assert eng.signal_to_legacy_status(eng.OFFEN, "binaer") == "nein"
    assert eng.signal_to_legacy_status(eng.NZ, "binaer") == "tnz"


def test_signal_to_legacy_unknown_typ_falls_back_to_abcd():
    assert eng.signal_to_legacy_status(eng.STARK, "irgendwas") == "A"
