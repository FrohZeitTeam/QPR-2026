"""Standalone-Inhaltstest für den QB3-Intake-Seed (Teil 1a, ärztl. verordnete
Maßnahmen + AKI/pHKP).

Validiert ``seed/intake/qb3_1a.yaml`` gegen das verbindliche Intake-Schema und
die fachlichen Regeln — OHNE DB, ohne Seeder-Import (reines YAML-Parsing):

* Top-Level: pruefteil == "1a", qb == "QB3", items[] vorhanden.
* item_codes liegen ausschließlich im AKTIVEN 1a-Katalog
  (``seed/checklists/qpr_2026_teil_1a_2026_2.yaml``), QB3-Teil.
* Jede Frage hat einen erlaubten input_kind und >= 1 Option.
* Alle Signale sind gültig (stark|teil|offen|nz).
* Jede Frage hat genau eine is_default_nz-Option und diese trägt Signal nz.
* Alle action_kinds sind gültig (dokument|prozess|nachweis); jede dokument-Aktion
  zeigt auf eine ID aus document_generator.REGISTRY.
* Leistungs-Gating: HKP-/AKI-/pHKP-Items besitzen je einen leistungsgegateten
  fact_key (leistung.hkp / leistung.aki / leistung.phkp) und eine
  "erbringen wir nicht"-nz-Option.
* FACHLICHE KORREKTUR (20-experten-review.md, Punkt 3c): KEINE Option/kein
  help_text der AKI-Potenzialerhebung erwähnt eine "2-Jahres-Ausnahme".
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from app.services.document_generator import REGISTRY

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_INTAKE_YAML = _BACKEND_DIR / "seed" / "intake" / "qb3_1a.yaml"
_ACTIVE_1A_CATALOG = _BACKEND_DIR / "seed" / "checklists" / "qpr_2026_teil_1a_2026_2.yaml"

_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}
_GATING_FACT_KEYS = {"leistung.hkp", "leistung.aki", "leistung.phkp"}

_REGISTRY_IDS = {t.id for t in REGISTRY}


# ── Fixtures ────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def intake() -> dict:
    assert _INTAKE_YAML.is_file(), f"Intake-YAML fehlt: {_INTAKE_YAML}"
    with _INTAKE_YAML.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="module")
def active_qb3_item_codes() -> set[str]:
    """QB3-item_codes des aktiven 1a-Katalogs (2026.2)."""
    assert _ACTIVE_1A_CATALOG.is_file(), f"Aktiver Katalog fehlt: {_ACTIVE_1A_CATALOG}"
    with _ACTIVE_1A_CATALOG.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    codes: set[str] = set()
    for qb in data.get("qbs", []):
        if qb.get("qb_key") != "QB3":
            continue
        for aspect in qb.get("aspects", []):
            for item in aspect.get("items", []):
                codes.add(item["item_code"])
    assert codes, "Aktiver 1a-Katalog enthält keine QB3-item_codes"
    return codes


def _iter_questions(intake: dict):
    """Yield (item_code, question_dict) über alle Items/Fragen."""
    for item in intake.get("items", []):
        code = item["item_code"]
        for q in item.get("questions", []):
            yield code, q


# ── Tests ───────────────────────────────────────────────────────────────────


def test_parses_and_top_level(intake):
    assert intake["pruefteil"] == "1a"
    assert intake["qb"] == "QB3"
    assert isinstance(intake.get("items"), list) and intake["items"], "items[] leer"


def test_item_codes_in_active_1a_catalog(intake, active_qb3_item_codes):
    """Jedes Intake-item_code existiert im aktiven 1a-QB3-Katalog — und der QB3-Teil
    ist vollständig abgedeckt (kein aktives QB3-Item ohne Intake-Inhalt)."""
    seen = [item["item_code"] for item in intake["items"]]
    assert len(seen) == len(set(seen)), f"Doppelte item_codes: {seen}"
    unknown = sorted(set(seen) - active_qb3_item_codes)
    assert not unknown, f"item_codes nicht im aktiven 1a-Katalog: {unknown}"
    missing = sorted(active_qb3_item_codes - set(seen))
    assert not missing, f"aktive QB3-Items ohne Intake-Inhalt: {missing}"


def test_every_question_well_formed(intake):
    """Jede Frage: gültiger input_kind, eindeutige question_key je Item, >= 1 Option."""
    for item in intake["items"]:
        keys = [q["question_key"] for q in item.get("questions", [])]
        assert keys, f"{item['item_code']}: keine Fragen"
        assert len(keys) == len(set(keys)), f"{item['item_code']}: doppelte question_key {keys}"
        for q in item["questions"]:
            assert q["input_kind"] in _VALID_INPUT_KINDS, (
                f"{item['item_code']}/{q['question_key']}: ungültiger input_kind {q['input_kind']!r}"
            )
            opts = q.get("options", [])
            assert len(opts) >= 1, (
                f"{item['item_code']}/{q['question_key']}: braucht >= 1 Option"
            )
            okeys = [o["option_key"] for o in opts]
            assert len(okeys) == len(set(okeys)), (
                f"{item['item_code']}/{q['question_key']}: doppelte option_key {okeys}"
            )
            for o in opts:
                assert o.get("label"), (
                    f"{item['item_code']}/{q['question_key']}/{o['option_key']}: label fehlt"
                )


def test_signals_valid(intake):
    for code, q in _iter_questions(intake):
        for o in q["options"]:
            assert o["signal"] in _VALID_SIGNALS, (
                f"{code}/{q['question_key']}/{o['option_key']}: ungültiges signal {o['signal']!r}"
            )


def test_default_nz_option_present_and_signalled(intake):
    """Genau eine is_default_nz-Option je Frage; diese trägt Signal nz."""
    for code, q in _iter_questions(intake):
        defaults = [o for o in q["options"] if o.get("is_default_nz")]
        assert len(defaults) == 1, (
            f"{code}/{q['question_key']}: genau eine is_default_nz-Option erwartet, "
            f"gefunden {len(defaults)}"
        )
        assert defaults[0]["signal"] == "nz", (
            f"{code}/{q['question_key']}: Default-Option muss Signal nz tragen"
        )


def test_action_kinds_and_dokument_targets_in_registry(intake):
    """Aktionen: gültiger kind; dokument-targets in document_generator.REGISTRY."""
    for code, q in _iter_questions(intake):
        for o in q["options"]:
            for a in o.get("actions", []):
                kind = a["kind"]
                target = a["target"]
                assert kind in _VALID_ACTION_KINDS, (
                    f"{code}/{q['question_key']}/{o['option_key']}: "
                    f"ungültiger action_kind {kind!r}"
                )
                assert target, (
                    f"{code}/{q['question_key']}/{o['option_key']}: action.target leer"
                )
                if kind == "dokument":
                    assert target in _REGISTRY_IDS, (
                        f"{code}/{q['question_key']}/{o['option_key']}: "
                        f"dokument-target {target!r} nicht in REGISTRY"
                    )


def test_nz_options_carry_no_action(intake):
    """nz-/Default-Optionen sind neutral: sie drängen keine Folge-Aktion auf."""
    for code, q in _iter_questions(intake):
        for o in q["options"]:
            if o.get("is_default_nz"):
                assert not o.get("actions"), (
                    f"{code}/{q['question_key']}/{o['option_key']}: "
                    "Default-nz-Option darf keine Aktion tragen"
                )


def test_non_default_options_have_neutral_followup(intake):
    """Jede Nicht-Default-Option (stark/teil/offen) trägt >= 1 Folge-Aktion
    (neutrale Lückenführung statt Sackgasse)."""
    for code, q in _iter_questions(intake):
        for o in q["options"]:
            if o.get("is_default_nz"):
                continue
            assert o.get("actions"), (
                f"{code}/{q['question_key']}/{o['option_key']}: "
                "Option ohne is_default_nz braucht >= 1 Aktion"
            )


def test_leistungs_gating_per_block(intake):
    """HKP-/AKI-/pHKP-Items sind über genau einen Leistungs-fact_key gegatet und
    bieten je Frage eine 'erbringen wir nicht'-nz-Option (Grundpflege-Dienste
    sehen keine HKP-Lücken).

    Inhaltliche (nicht-Gating) fact_keys auf Follow-up-Fragen sind erlaubt und
    seit P4 auch erwünscht (Projektion in facts_service._project_intake).
    """
    expected_gate = {"QB3.1": "leistung.hkp", "QB3.2": "leistung.aki", "QB3.3": "leistung.phkp"}

    gating_keys_per_block: dict[str, set[str]] = {b: set() for b in expected_gate}
    for item in intake["items"]:
        block = item["item_code"].rsplit(".", 1)[0]  # z. B. "QB3.1"
        assert block in expected_gate, f"unerwarteter Block {block}"
        for q in item["questions"]:
            fk = q.get("fact_key")
            if fk is not None and fk in _GATING_FACT_KEYS:
                # Gating fact_key: muss zum richtigen Block gehören.
                assert fk == expected_gate[block], (
                    f"{item['item_code']}: Leistungs-Gate {fk!r} passt nicht zu Block {block!r}"
                )
                gating_keys_per_block[block].add(fk)
            # Jede Frage muss eine nz-Option als Default tragen (Leistungs-n.z.).
            assert any(o.get("is_default_nz") and o["signal"] == "nz" for o in q["options"]), (
                f"{item['item_code']}/{q['question_key']}: fehlende nz-Default-Option"
            )

    # Pro Block muss der korrekte Leistungs-fact_key mindestens einmal vorkommen.
    for block, want in expected_gate.items():
        assert want in gating_keys_per_block[block], (
            f"Block {block}: erwartetes Leistungs-Gate {want!r} nicht gesetzt"
        )


def test_no_two_year_exception_at_aki_potenzialerhebung(intake):
    """FACHLICHE PFLICHT-KORREKTUR: Die AKI-Potenzialerhebung (Muster 62A) folgt
    dem 6-Monats-Regelintervall. KEIN Text (prompt/help_text/Option) darf eine
    '2-Jahres-Ausnahme' o. Ä. als Regel suggerieren."""
    # Verbotene Formulierungen (case-insensitiv, tolerant ggü. Schreibweisen).
    forbidden = re.compile(r"2\s*-?\s*jahres?\s*-?\s*ausnahme", re.IGNORECASE)

    # Prüfe insbesondere QB3.2.3 (verordnungsgemäße Erbringung + Potenzialerhebung),
    # aber sicherheitshalber jede AKI-Frage, die "Potenzialerhebung" thematisiert.
    checked = 0
    for item in intake["items"]:
        if not item["item_code"].startswith("QB3.2"):
            continue
        for q in item["questions"]:
            texts = [q.get("prompt", ""), q.get("help_text", "") or ""]
            for o in q["options"]:
                texts.append(o.get("label", ""))
                texts.append(o.get("helptext", "") or "")
                for a in o.get("actions", []):
                    texts.append(a.get("target", ""))
            blob = " ".join(texts)
            if "potenzial" in blob.lower():
                checked += 1
            assert not forbidden.search(blob), (
                f"{item['item_code']}/{q['question_key']}: verbotene "
                f"'2-Jahres-Ausnahme'-Formulierung bei AKI-Potenzialerhebung"
            )

    assert checked >= 1, "Erwartet >= 1 AKI-Frage mit Bezug zur Potenzialerhebung"


def test_aki_potenzialerhebung_states_six_month_interval(intake):
    """Positiv-Gegenstück: Die AKI-Potenzialerhebung benennt das 6-Monats-Intervall
    (Muster 62A) ausdrücklich — damit die Korrektur nicht durch Auslassung 'besteht'."""
    q323 = None
    for item in intake["items"]:
        if item["item_code"] == "QB3.2.3":
            q323 = item["questions"][0]
            break
    assert q323 is not None, "QB3.2.3 (AKI-Erbringung/Potenzialerhebung) fehlt"

    blob = " ".join(
        [q323.get("prompt", ""), q323.get("help_text", "") or ""]
        + [o.get("label", "") for o in q323["options"]]
        + [a.get("target", "") for o in q323["options"] for a in o.get("actions", [])]
    ).lower()
    assert "6-monats" in blob or "6 monat" in blob or "alle 6 monate" in blob, (
        "QB3.2.3 muss das 6-Monats-Regelintervall der Potenzialerhebung benennen"
    )
    assert "62a" in blob, "QB3.2.3 muss Muster 62A referenzieren"
