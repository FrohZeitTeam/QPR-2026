"""Standalone-Validierung des QB2-Intake-Inhalts (Teil 1a).

Prueft seed/intake/qb2_1a.yaml gegen das Intake-Schema und die Inhaltsregeln,
OHNE seed_intake oder die Datenbank (der Loader/Seeder wird separat gebaut):

  * gueltiges YAML mit pruefteil/qb/items;
  * jede Frage hat >= 1 Option;
  * alle option.signal in {stark, teil, offen, nz};
  * jede dokument-Aktion zeigt auf eine existierende
    document_generator.REGISTRY-Template-ID;
  * alle item_codes existieren im aktiven 1a-Katalog
    (seed/checklists/qpr_2026_teil_1a_2026_2.yaml);
  * Leistungs-Relevanz: pro auftragsabhaengigem Aspekt mind. eine
    "wird nicht angeboten" -> signal nz / is_default_nz Option (QB2-Kernpunkt).

Lauf: source .venv/bin/activate && python -m pytest tests/test_intake_content_qb2.py -q
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from app.services.document_generator import REGISTRY

# Pfade relativ zum Backend-Root (tests/ liegt direkt darunter).
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_INTAKE_YAML = _BACKEND_ROOT / "seed" / "intake" / "qb2_1a.yaml"
_ACTIVE_CATALOG = _BACKEND_ROOT / "seed" / "checklists" / "qpr_2026_teil_1a_2026_2.yaml"

_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}

_REGISTRY_IDS = {t.id for t in REGISTRY}


def _load_yaml(path: Path) -> dict:
    assert path.exists(), f"Datei fehlt: {path}"
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="module")
def doc() -> dict:
    """Geparste QB2-1a-Intake-YAML (einmal pro Modul)."""
    return _load_yaml(_INTAKE_YAML)


@pytest.fixture(scope="module")
def active_item_codes() -> set[str]:
    """Alle QB2-item_codes aus dem aktiven 1a-Katalog (2026.2)."""
    catalog = _load_yaml(_ACTIVE_CATALOG)
    codes: set[str] = set()
    for qb in catalog.get("qbs", []):
        for aspect in qb.get("aspects", []):
            for item in aspect.get("items", []):
                code = item.get("item_code")
                if code:
                    codes.add(code)
    assert codes, "Aktiver Katalog enthaelt keine item_codes"
    return codes


def _iter_questions(doc: dict):
    """(item_code, question)-Paare."""
    for item in doc.get("items", []):
        for question in item.get("questions", []):
            yield item["item_code"], question


def _iter_options(doc: dict):
    """(item_code, question_key, option)-Tripel."""
    for item in doc.get("items", []):
        for question in item.get("questions", []):
            for option in question.get("options", []):
                yield item["item_code"], question["question_key"], option


def _iter_actions(doc: dict):
    """(item_code, question_key, option_key, action)-Tupel."""
    for item_code, q_key, option in _iter_options({"items": doc.get("items", [])}):
        for action in option.get("actions", []) or []:
            yield item_code, q_key, option["option_key"], action


# --------------------------------------------------------------------------- #
# Struktur / Schema
# --------------------------------------------------------------------------- #
def test_yaml_is_valid_and_top_level(doc: dict) -> None:
    assert isinstance(doc, dict)
    assert doc.get("pruefteil") == "1a"
    assert doc.get("qb") == "QB2"
    assert isinstance(doc.get("items"), list) and doc["items"], "items fehlt/leer"


def test_items_have_unique_codes_and_questions(doc: dict) -> None:
    seen: set[str] = set()
    for item in doc["items"]:
        code = item.get("item_code")
        assert isinstance(code, str) and code.startswith("QB2."), f"ungueltiger item_code: {code!r}"
        assert code not in seen, f"doppelter item_code: {code}"
        seen.add(code)
        assert isinstance(item.get("questions"), list) and item["questions"], \
            f"{code}: keine questions"


def test_question_keys_unique_per_item(doc: dict) -> None:
    for item in doc["items"]:
        keys = [q["question_key"] for q in item["questions"]]
        assert len(keys) == len(set(keys)), f"{item['item_code']}: doppelte question_key {keys}"


def test_question_fields_valid(doc: dict) -> None:
    for code, q in _iter_questions(doc):
        assert isinstance(q.get("question_key"), str) and q["question_key"], f"{code}: question_key fehlt"
        assert isinstance(q.get("prompt"), str) and q["prompt"].strip(), f"{code}/{q.get('question_key')}: prompt fehlt"
        assert q.get("input_kind") in _VALID_INPUT_KINDS, \
            f"{code}/{q['question_key']}: input_kind {q.get('input_kind')!r} ungueltig"
        assert isinstance(q.get("required", False), bool), f"{code}/{q['question_key']}: required nicht bool"


def test_each_question_has_at_least_one_option(doc: dict) -> None:
    for code, q in _iter_questions(doc):
        opts = q.get("options")
        assert isinstance(opts, list) and len(opts) >= 1, \
            f"{code}/{q['question_key']}: braucht >= 1 Option"


def test_option_keys_unique_per_question(doc: dict) -> None:
    for item in doc["items"]:
        for q in item["questions"]:
            keys = [o["option_key"] for o in q["options"]]
            assert len(keys) == len(set(keys)), \
                f"{item['item_code']}/{q['question_key']}: doppelte option_key {keys}"


# --------------------------------------------------------------------------- #
# Signale & Optionen
# --------------------------------------------------------------------------- #
def test_all_signals_valid(doc: dict) -> None:
    for code, q_key, option in _iter_options(doc):
        sig = option.get("signal")
        assert sig in _VALID_SIGNALS, \
            f"{code}/{q_key}/{option.get('option_key')}: signal {sig!r} nicht in {_VALID_SIGNALS}"


def test_option_fields_valid(doc: dict) -> None:
    for code, q_key, option in _iter_options(doc):
        assert isinstance(option.get("option_key"), str) and option["option_key"], \
            f"{code}/{q_key}: option_key fehlt"
        assert isinstance(option.get("label"), str) and option["label"].strip(), \
            f"{code}/{q_key}/{option['option_key']}: label fehlt"
        assert isinstance(option.get("is_default_nz", False), bool), \
            f"{code}/{q_key}/{option['option_key']}: is_default_nz nicht bool"


def test_default_nz_options_carry_nz_signal(doc: dict) -> None:
    """is_default_nz darf nur an nz-Optionen gesetzt sein."""
    for code, q_key, option in _iter_options(doc):
        if option.get("is_default_nz"):
            assert option["signal"] == "nz", \
                f"{code}/{q_key}/{option['option_key']}: is_default_nz aber signal != nz"


def test_gap_options_have_action(doc: dict) -> None:
    """Jede 'Luecke'-Option (signal teil/offen) traegt mind. eine Aktion."""
    for code, q_key, option in _iter_options(doc):
        if option["signal"] in {"teil", "offen"}:
            actions = option.get("actions") or []
            assert len(actions) >= 1, \
                f"{code}/{q_key}/{option['option_key']}: Luecke ohne Aktion"


# --------------------------------------------------------------------------- #
# Aktionen
# --------------------------------------------------------------------------- #
def test_action_kinds_valid(doc: dict) -> None:
    for code, q_key, o_key, action in _iter_actions(doc):
        assert action.get("kind") in _VALID_ACTION_KINDS, \
            f"{code}/{q_key}/{o_key}: action kind {action.get('kind')!r} ungueltig"
        assert isinstance(action.get("target"), str) and action["target"].strip(), \
            f"{code}/{q_key}/{o_key}: action target fehlt"


def test_all_dokument_targets_exist_in_registry(doc: dict) -> None:
    """Jedes kind=dokument-target ist eine existierende REGISTRY-Template-ID."""
    bad: list[str] = []
    for code, q_key, o_key, action in _iter_actions(doc):
        if action["kind"] == "dokument" and action["target"] not in _REGISTRY_IDS:
            bad.append(f"{code}/{q_key}/{o_key} -> {action['target']}")
    assert not bad, "Unbekannte dokument-targets (nicht in REGISTRY):\n" + "\n".join(bad)


# --------------------------------------------------------------------------- #
# item_codes gegen aktiven Katalog
# --------------------------------------------------------------------------- #
def test_all_item_codes_exist_in_active_catalog(doc: dict, active_item_codes: set[str]) -> None:
    declared = [item["item_code"] for item in doc["items"]]
    unknown = [c for c in declared if c not in active_item_codes]
    assert not unknown, (
        "item_codes nicht im aktiven 1a-Katalog (qpr_2026_teil_1a_2026_2.yaml): "
        f"{unknown}"
    )


def test_only_qb2_item_codes(doc: dict) -> None:
    for item in doc["items"]:
        assert item["item_code"].startswith("QB2."), f"Nicht-QB2-Code: {item['item_code']}"


# --------------------------------------------------------------------------- #
# Leistungs-Relevanz (QB2-Kernpunkt)
# --------------------------------------------------------------------------- #
def test_leistungs_relevanz_facts_present(doc: dict) -> None:
    """Es gibt mind. eine Frage mit fact_key 'leistung.*' (Leistungsprofil-Anker)."""
    leistung_facts = [
        q.get("fact_key")
        for _, q in _iter_questions(doc)
        if isinstance(q.get("fact_key"), str) and q["fact_key"].startswith("leistung.")
    ]
    assert leistung_facts, "Kein Leistungs-Relevanz-fact_key (leistung.*) gefunden"


def test_leistungs_relevanz_questions_have_nz_default(doc: dict) -> None:
    """Jede Leistungs-Relevanz-Frage (fact_key leistung.*) bietet eine
    neutrale 'wird nicht angeboten/vereinbart' -> nz / is_default_nz Option."""
    checked = 0
    for code, q in _iter_questions(doc):
        fact_key = q.get("fact_key")
        if not (isinstance(fact_key, str) and fact_key.startswith("leistung.")):
            continue
        checked += 1
        nz_defaults = [
            o for o in q["options"]
            if o["signal"] == "nz" and o.get("is_default_nz") is True
        ]
        assert nz_defaults, (
            f"{code}/{q['question_key']} (Leistungs-Relevanz {fact_key}): "
            "keine nz/is_default_nz-Option ('wird nicht angeboten')"
        )
    assert checked >= 1, "Keine Leistungs-Relevanz-Frage zum Pruefen gefunden"


def test_nz_options_have_no_action(doc: dict) -> None:
    """nz-Optionen ('nicht pruefgegenstaendlich') erzeugen keine Folge-Aktion
    (keine Schein-Luecke)."""
    for code, q_key, option in _iter_options(doc):
        if option["signal"] == "nz":
            assert not (option.get("actions") or []), \
                f"{code}/{q_key}/{option['option_key']}: nz-Option sollte keine Aktion tragen"
