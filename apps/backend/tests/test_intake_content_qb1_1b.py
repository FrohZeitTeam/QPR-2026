"""Standalone-Validierung des QB1-Intake-Inhalts (Teil 1b).

Prueft seed/intake/qb1_1b.yaml gegen das Intake-Schema und die Inhaltsregeln,
OHNE seed_intake oder die Datenbank (der Loader/Seeder wird separat gebaut):

  * gueltiges YAML mit pruefteil/qb/items;
  * item_codes == aktive QB1-Codes aus qpr_2026_teil_1b_2026_2.yaml;
  * jede Frage hat >= 1 Option;
  * gueltige signals (stark|teil|offen|nz), input_kinds, action_kinds;
  * alle dokument-targets existieren in document_generator.REGISTRY;
  * alle action-targets <= 120 Zeichen;
  * keine klinischen Begriffe (dekubitus/braden/wunde) in Options/Prompts.

Lauf: source .venv/bin/activate && python -m pytest tests/test_intake_content_qb1_1b.py -q
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from app.services.document_generator import REGISTRY

# Pfade relativ zum Backend-Root (tests/ liegt direkt darunter).
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_INTAKE_YAML = _BACKEND_ROOT / "seed" / "intake" / "qb1_1b.yaml"
_ACTIVE_CATALOG = _BACKEND_ROOT / "seed" / "checklists" / "qpr_2026_teil_1b_2026_2.yaml"

_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}
_MAX_TARGET_LEN = 120

# Klinische Begriffe, die in einem 1b-Betreuungsdienst-Intake nicht vorkommen duerfen.
_CLINICAL_TERMS = re.compile(r"\b(dekubitus|braden|norton|wunde|wundversorgung)\b", re.IGNORECASE)

_REGISTRY_IDS = {t.id for t in REGISTRY}


def _load_yaml(path: Path) -> dict:
    assert path.exists(), f"Datei fehlt: {path}"
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="module")
def doc() -> dict:
    """Geparste QB1-1b-Intake-YAML (einmal pro Modul)."""
    return _load_yaml(_INTAKE_YAML)


@pytest.fixture(scope="module")
def active_qb1_item_codes() -> set[str]:
    """Alle QB1-item_codes aus dem aktiven 1b-Katalog (2026.2)."""
    catalog = _load_yaml(_ACTIVE_CATALOG)
    codes: set[str] = set()
    for qb in catalog.get("qbs", []):
        if qb.get("qb_key") != "QB1":
            continue
        for aspect in qb.get("aspects", []):
            for item in aspect.get("items", []):
                code = item.get("item_code")
                if code:
                    codes.add(code)
    assert codes, "Aktiver 1b-Katalog enthaelt keine QB1-item_codes"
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
    assert doc.get("pruefteil") == "1b"
    assert doc.get("qb") == "QB1"
    assert isinstance(doc.get("items"), list) and doc["items"], "items fehlt/leer"


def test_items_have_unique_codes_and_questions(doc: dict) -> None:
    seen: set[str] = set()
    for item in doc["items"]:
        code = item.get("item_code")
        assert isinstance(code, str) and code.startswith("QB1."), f"ungueltiger item_code: {code!r}"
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
        assert isinstance(q.get("question_key"), str) and q["question_key"], \
            f"{code}: question_key fehlt"
        assert isinstance(q.get("prompt"), str) and q["prompt"].strip(), \
            f"{code}/{q.get('question_key')}: prompt fehlt"
        assert q.get("input_kind") in _VALID_INPUT_KINDS, \
            f"{code}/{q['question_key']}: input_kind {q.get('input_kind')!r} ungueltig"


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
    """Jede Luecken-/Teil-Option (signal teil/offen) traegt mind. eine Aktion."""
    for code, q_key, option in _iter_options(doc):
        if option["signal"] in {"teil", "offen"}:
            actions = option.get("actions") or []
            assert len(actions) >= 1, \
                f"{code}/{q_key}/{option['option_key']}: Luecke ohne Aktion"


def test_nz_options_have_no_action(doc: dict) -> None:
    """nz-Optionen tragen i. d. R. keine Aktion (keine Schein-Luecke)."""
    for code, q_key, option in _iter_options(doc):
        if option["signal"] == "nz":
            assert not (option.get("actions") or []), \
                f"{code}/{q_key}/{option['option_key']}: nz-Option sollte keine Aktion tragen"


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
            bad.append(f"{code}/{q_key}/{o_key} -> {action['target']!r}")
    assert not bad, "Unbekannte dokument-targets (nicht in REGISTRY):\n" + "\n".join(bad)


def test_all_targets_max_length(doc: dict) -> None:
    """Kein action-target darf laenger als 120 Zeichen sein (Postgres-Constraint)."""
    violations: list[str] = []
    for code, q_key, o_key, action in _iter_actions(doc):
        t = action.get("target", "")
        if len(t) > _MAX_TARGET_LEN:
            violations.append(
                f"{code}/{q_key}/{o_key}: target laenger als {_MAX_TARGET_LEN} Zeichen "
                f"(ist {len(t)}): {t!r}"
            )
    assert not violations, "Target-Laengen ueberschritten:\n" + "\n".join(violations)


# --------------------------------------------------------------------------- #
# item_codes gegen aktiven 1b-Katalog (QB1)
# --------------------------------------------------------------------------- #
def test_all_item_codes_exist_in_active_catalog(doc: dict, active_qb1_item_codes: set[str]) -> None:
    declared = [item["item_code"] for item in doc["items"]]
    unknown = [c for c in declared if c not in active_qb1_item_codes]
    assert not unknown, (
        "item_codes nicht im aktiven 1b-QB1-Katalog (qpr_2026_teil_1b_2026_2.yaml): "
        f"{unknown}"
    )


def test_only_qb1_item_codes(doc: dict) -> None:
    for item in doc["items"]:
        assert item["item_code"].startswith("QB1."), \
            f"Nicht-QB1-Code: {item['item_code']}"


def test_exact_qb1_item_codes_covered(doc: dict, active_qb1_item_codes: set[str]) -> None:
    """Alle QB1-Codes des aktiven 1b-Katalogs muessen im Intake vertreten sein."""
    declared = {item["item_code"] for item in doc["items"]}
    missing = active_qb1_item_codes - declared
    assert not missing, (
        f"QB1-item_codes im Katalog, aber nicht im Intake: {sorted(missing)}"
    )


# --------------------------------------------------------------------------- #
# Fachliche Korrektheit (1b-spezifisch)
# --------------------------------------------------------------------------- #
def test_no_clinical_terms_in_1b(doc: dict) -> None:
    """1b-Betreuungsdienst: keine klinischen Begriffe (dekubitus/braden/wunde)."""
    violations: list[str] = []
    for code, q in _iter_questions(doc):
        for text_field in (q.get("prompt", ""), q.get("help_text", "")):
            if _CLINICAL_TERMS.search(text_field):
                violations.append(f"{code}/{q['question_key']}: klinischer Begriff in Frage: {text_field!r}")
    for code, q_key, option in _iter_options(doc):
        label = option.get("label", "")
        if _CLINICAL_TERMS.search(label):
            violations.append(f"{code}/{q_key}/{option['option_key']}: klinischer Begriff in Label: {label!r}")
    assert not violations, "Klinische Begriffe in 1b-Intake gefunden:\n" + "\n".join(violations)
