"""Standalone-Inhaltstest für das QB5-Intake (Teil 1a — QM & Hygiene).

Validiert seed/intake/qb5_1a.yaml ENTKOPPELT von der DB/seed_intake.py:
- YAML lädt & hat das erwartete Schema (pruefteil/qb/items);
- jede Frage hat >= 1 Option, gültige input_kind/signal/action_kind;
- dokument-Aktionsziele existieren in document_generator.REGISTRY;
- item_codes liegen im AKTIVEN 1a-Katalog (qpr_2026_teil_1a_2026_2.yaml),
  Aspekte QB5.1 (QM) + QB5.2 (Hygiene);
- KEINE Option-Labels mit „geeignet"/„konform" ohne Nachweis-/Datums-Anker
  (QB5-Besonderheit: objektive statt normativ-undefinierter ja/nein-Optionen);
- jede „Lücke"-Option (signal offen) ist neutral und trägt eine Aktion.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

# ── Pfade (relativ zur Testdatei, nicht zum CWD) ────────────────────────────
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_INTAKE_YAML = _BACKEND_DIR / "seed" / "intake" / "qb5_1a.yaml"
_ACTIVE_CATALOG = _BACKEND_DIR / "seed" / "checklists" / "qpr_2026_teil_1a_2026_2.yaml"

_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}

# Begriffe, die ohne Nachweis-/Datums-Anker normativ-undefiniert sind (QB5).
_FORBIDDEN_LABEL_TERMS = ("geeignet", "konform")
# Anker, die eine objektive Verankerung belegen (Datum/Frist/Beleg/Nachweis …).
_ANCHOR_TERMS = (
    "dokument", "protokoll", "nachweis", "datum", "12 monate", "jähr", "jahr",
    "unterschrieben", "register", "frist", "beleg", "stand", "hinterlegt",
    "monatlich", "quartal", "kontrolle", "soll", "ist",
)


# ── Fixtures / Loader ───────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def intake() -> dict:
    assert _INTAKE_YAML.exists(), f"Intake-YAML fehlt: {_INTAKE_YAML}"
    with _INTAKE_YAML.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict), "YAML-Wurzel muss ein Mapping sein"
    return data


@pytest.fixture(scope="module")
def items(intake: dict) -> list[dict]:
    items = intake.get("items")
    assert isinstance(items, list) and items, "items muss eine nicht-leere Liste sein"
    return items


@pytest.fixture(scope="module")
def active_qb5_item_codes() -> set[str]:
    """Alle QB5-item_codes des aktiven 1a-Katalogs (2026.2)."""
    assert _ACTIVE_CATALOG.exists(), f"Aktiver Katalog fehlt: {_ACTIVE_CATALOG}"
    with _ACTIVE_CATALOG.open(encoding="utf-8") as fh:
        catalog = yaml.safe_load(fh)
    codes: set[str] = set()
    for qb in catalog.get("qbs", []):
        if qb.get("qb_key") != "QB5":
            continue
        for aspect in qb.get("aspects", []):
            for item in aspect.get("items", []):
                codes.add(item["item_code"])
    assert codes, "Keine QB5-item_codes im aktiven Katalog gefunden"
    return codes


@pytest.fixture(scope="module")
def registry_ids() -> set[str]:
    from app.services.document_generator import REGISTRY

    return {t.id for t in REGISTRY}


def _iter_questions(items: list[dict]):
    for item in items:
        for q in item.get("questions", []):
            yield item["item_code"], q


def _iter_options(items: list[dict]):
    for item_code, q in _iter_questions(items):
        for opt in q.get("options", []):
            yield item_code, q["question_key"], opt


# ── Tests ───────────────────────────────────────────────────────────────────
def test_header_is_1a_qb5(intake: dict):
    assert intake.get("pruefteil") == "1a"
    assert intake.get("qb") == "QB5"


def test_item_codes_unique_and_present(items: list[dict]):
    codes = [it["item_code"] for it in items]
    assert len(codes) == len(set(codes)), "item_codes müssen eindeutig sein"
    # QM & Hygiene = QB5.1.* + QB5.2.*
    assert all(c.startswith(("QB5.1.", "QB5.2.")) for c in codes), codes


def test_item_codes_in_active_1a_catalog(items: list[dict], active_qb5_item_codes: set[str]):
    """Jeder item_code muss im aktiven 1a-Katalog existieren."""
    for it in items:
        assert it["item_code"] in active_qb5_item_codes, (
            f"{it['item_code']} fehlt im aktiven 1a-Katalog {active_qb5_item_codes}"
        )


def test_covers_qm_and_hygiene_aspects(items: list[dict]):
    """Beide Zielaspekte des 1a-QM/Hygiene-Pakets sind abgedeckt."""
    codes = {it["item_code"] for it in items}
    assert any(c.startswith("QB5.1.") for c in codes), "QM-Aspekt QB5.1 fehlt"
    assert any(c.startswith("QB5.2.") for c in codes), "Hygiene-Aspekt QB5.2 fehlt"


def test_every_question_has_key_prompt_and_options(items: list[dict]):
    seen_keys: set[tuple[str, str]] = set()
    for item in items:
        questions = item.get("questions", [])
        assert questions, f"{item['item_code']}: keine questions"
        for q in questions:
            assert q.get("question_key"), f"{item['item_code']}: question_key fehlt"
            assert q.get("prompt"), f"{item['item_code']}/{q.get('question_key')}: prompt fehlt"
            # question_key je Item eindeutig
            key = (item["item_code"], q["question_key"])
            assert key not in seen_keys, f"doppelter question_key {key}"
            seen_keys.add(key)
            opts = q.get("options", [])
            assert len(opts) >= 1, f"{key}: Frage braucht >= 1 Option"


def test_input_kinds_valid(items: list[dict]):
    for item_code, q in _iter_questions(items):
        ik = q.get("input_kind", "single")
        assert ik in _VALID_INPUT_KINDS, f"{item_code}/{q['question_key']}: input_kind {ik!r} ungültig"


def test_option_keys_unique_per_question(items: list[dict]):
    for item_code, q in _iter_questions(items):
        keys = [o["option_key"] for o in q.get("options", [])]
        assert len(keys) == len(set(keys)), f"{item_code}/{q['question_key']}: doppelte option_keys {keys}"


def test_all_signals_valid(items: list[dict]):
    for item_code, qkey, opt in _iter_options(items):
        sig = opt.get("signal")
        assert sig in _VALID_SIGNALS, f"{item_code}/{qkey}/{opt.get('option_key')}: signal {sig!r} ungültig"


def test_action_kinds_valid(items: list[dict]):
    for item_code, qkey, opt in _iter_options(items):
        for act in opt.get("actions", []) or []:
            kind = act.get("kind")
            assert kind in _VALID_ACTION_KINDS, (
                f"{item_code}/{qkey}/{opt['option_key']}: action_kind {kind!r} ungültig"
            )
            assert (act.get("target") or "").strip(), (
                f"{item_code}/{qkey}/{opt['option_key']}: Aktion ohne target"
            )


def test_dokument_targets_in_registry(items: list[dict], registry_ids: set[str]):
    """Jedes dokument-Aktionsziel muss eine reale Vorlage in der REGISTRY sein."""
    for item_code, qkey, opt in _iter_options(items):
        for act in opt.get("actions", []) or []:
            if act.get("kind") == "dokument":
                target = act.get("target")
                assert target in registry_ids, (
                    f"{item_code}/{qkey}/{opt['option_key']}: dokument-target {target!r} "
                    f"nicht in document_generator.REGISTRY"
                )


def test_gap_options_neutral_and_actionable(items: list[dict]):
    """Jede Lücke-Option (signal offen) trägt eine Folge-Aktion (neutral statt „Versager")."""
    for item_code, qkey, opt in _iter_options(items):
        if opt.get("signal") == "offen":
            actions = opt.get("actions") or []
            assert actions, (
                f"{item_code}/{qkey}/{opt['option_key']}: offene Lücke-Option ohne Aktion"
            )


def test_at_most_one_default_nz_per_question(items: list[dict]):
    for item_code, q in _iter_questions(items):
        defaults = [o for o in q.get("options", []) if o.get("is_default_nz")]
        assert len(defaults) <= 1, (
            f"{item_code}/{q['question_key']}: mehr als eine is_default_nz-Option"
        )


def test_no_normative_labels_without_anchor(items: list[dict]):
    """QB5-Kern: keine „geeignet"/„konform"-Labels ohne objektiven Nachweis-/Datums-Anker."""
    offenders: list[str] = []
    for item_code, qkey, opt in _iter_options(items):
        label = (opt.get("label") or "").lower()
        if any(term in label for term in _FORBIDDEN_LABEL_TERMS):
            if not any(anchor in label for anchor in _ANCHOR_TERMS):
                offenders.append(f"{item_code}/{qkey}/{opt['option_key']}: {opt.get('label')!r}")
    assert not offenders, "Normativ-undefinierte Optionslabels ohne Anker:\n" + "\n".join(offenders)


def test_no_normative_prompts_without_anchor(items: list[dict]):
    """Auch die Frage-Prompts dürfen nicht das alte ja/nein-Muster („geeignet?"/„konform?") tragen."""
    pattern = re.compile(r"(geeignet|konform)\s*\??", re.IGNORECASE)
    offenders = [
        f"{item_code}/{q['question_key']}: {q['prompt']!r}"
        for item_code, q in _iter_questions(items)
        if pattern.search(q.get("prompt", ""))
    ]
    assert not offenders, "Prompts mit normativ-undefiniertem Wording:\n" + "\n".join(offenders)
