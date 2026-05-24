"""Standalone-Inhaltstest fuer das QB3-1b-Intake (Teil 1b — QM & Hygiene).

Validiert seed/intake/qb3_1b.yaml ENTKOPPELT von der DB/seed_intake.py:

- YAML laedt und hat das erwartete Schema (pruefteil/qb/items);
- item_codes == aktive 1b-QB3-Codes aus qpr_2026_teil_1b_2026_2.yaml;
- jede Frage hat >= 1 Option, gueltige input_kind/signal/action_kind;
- dokument-Aktionsziele existieren in document_generator.REGISTRY;
- alle action.target <= 120 Zeichen;
- KEINE normativ-undefinierte ja/nein-Frage (\"geeignet\"/\"konform\") ohne
  Nachweis-/Datums-Anker (QB3/1b-Kernpflicht, Persona-Befunde Aydin/Pohl);
- jede offen-Option traegt eine Folge-Aktion (neutral, nicht selbstbelastend);
- max. eine is_default_nz je Frage.

Ausfuehren: python -m pytest tests/test_intake_content_qb3_1b.py -q
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

# ── Pfade (relativ zur Testdatei, nicht zum CWD) ────────────────────────────
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_INTAKE_YAML = _BACKEND_DIR / "seed" / "intake" / "qb3_1b.yaml"
_ACTIVE_CATALOG = _BACKEND_DIR / "seed" / "checklists" / "qpr_2026_teil_1b_2026_2.yaml"

_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}

# Begriffe, die ohne Nachweis-/Datums-Anker normativ-undefiniert sind.
# (Persona-Befunde Aydin QB3.1.1/QB3.3.4; Pohl QB5.2.2-Analogie fuer 1b QB3.2.2)
_FORBIDDEN_LABEL_TERMS = ("geeignet", "konform")
# Objektive Anker, die eine messbare Verankering belegen.
_ANCHOR_TERMS = (
    "dokument", "protokoll", "nachweis", "datum", "12 monate", "jaehr", "jahr",
    "unterschrieben", "register", "frist", "beleg", "stand", "hinterlegt",
    "monatlich", "quartal", "kontrolle", "soll", "ist", "abgelegt", "vorhanden",
)

# Maximale Laenge eines einzelnen action.target.
_MAX_TARGET_LEN = 120

# Erwartete item_codes (QB3.1.* + QB3.2.* + QB3.3.*).
_EXPECTED_ITEM_CODES = {
    "QB3.1.1", "QB3.1.2", "QB3.1.3", "QB3.1.4",
    "QB3.2.1", "QB3.2.2", "QB3.2.3", "QB3.2.4",
    "QB3.3.1", "QB3.3.2", "QB3.3.3", "QB3.3.4", "QB3.3.5",
}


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
    result = intake.get("items")
    assert isinstance(result, list) and result, "items muss eine nicht-leere Liste sein"
    return result


@pytest.fixture(scope="module")
def active_qb3_1b_item_codes() -> set[str]:
    """Alle QB3-item_codes des aktiven 1b-Katalogs (2026.2)."""
    assert _ACTIVE_CATALOG.exists(), f"Aktiver 1b-Katalog fehlt: {_ACTIVE_CATALOG}"
    with _ACTIVE_CATALOG.open(encoding="utf-8") as fh:
        catalog = yaml.safe_load(fh)
    codes: set[str] = set()
    for qb in catalog.get("qbs", []):
        if qb.get("qb_key") != "QB3":
            continue
        for aspect in qb.get("aspects", []):
            for item in aspect.get("items", []):
                codes.add(item["item_code"])
    assert codes, "Keine QB3-item_codes im aktiven 1b-Katalog gefunden"
    return codes


@pytest.fixture(scope="module")
def registry_ids() -> set[str]:
    from app.services.document_generator import REGISTRY

    return {t.id for t in REGISTRY}


def _iter_questions(items: list[dict]):
    """Yield (item_code, question_dict) ueber alle Items."""
    for item in items:
        for q in item.get("questions", []):
            yield item["item_code"], q


def _iter_options(items: list[dict]):
    """Yield (item_code, question_key, option_dict) ueber alle Optionen."""
    for item_code, q in _iter_questions(items):
        for opt in q.get("options", []):
            yield item_code, q["question_key"], opt


# ── Tests ───────────────────────────────────────────────────────────────────

def test_header_is_1b_qb3(intake: dict):
    """Top-Level-Header muss pruefteil 1b und qb QB3 tragen."""
    assert intake.get("pruefteil") == "1b", "pruefteil muss '1b' sein"
    assert intake.get("qb") == "QB3", "qb muss 'QB3' sein"


def test_item_codes_unique_and_cover_all_expected(items: list[dict]):
    """Genau die 13 erwarteten item_codes, keine Duplikate."""
    codes = [it["item_code"] for it in items]
    assert len(codes) == len(set(codes)), f"Doppelte item_codes: {codes}"
    found = set(codes)
    missing = sorted(_EXPECTED_ITEM_CODES - found)
    extra = sorted(found - _EXPECTED_ITEM_CODES)
    assert not missing, f"Fehlende item_codes: {missing}"
    assert not extra, f"Unerwartete item_codes: {extra}"


def test_item_codes_in_active_1b_catalog(
    items: list[dict], active_qb3_1b_item_codes: set[str]
):
    """Jeder item_code muss im aktiven 1b-Katalog existieren."""
    for it in items:
        assert it["item_code"] in active_qb3_1b_item_codes, (
            f"{it['item_code']} fehlt im aktiven 1b-Katalog {active_qb3_1b_item_codes}"
        )


def test_covers_all_three_aspects(items: list[dict]):
    """Alle drei QB3-Aspekte (QB3.1, QB3.2, QB3.3) sind abgedeckt."""
    codes = {it["item_code"] for it in items}
    assert any(c.startswith("QB3.1.") for c in codes), "QM-Aspekt QB3.1 fehlt"
    assert any(c.startswith("QB3.2.") for c in codes), "Hygiene-Aspekt QB3.2 fehlt"
    assert any(c.startswith("QB3.3.") for c in codes), "Leitung-Aspekt QB3.3 fehlt"


def test_every_question_has_key_prompt_and_options(items: list[dict]):
    """Jede Frage: question_key, prompt und >= 1 Option; question_key je Item eindeutig."""
    seen_keys: set[tuple[str, str]] = set()
    for item in items:
        questions = item.get("questions", [])
        assert questions, f"{item['item_code']}: keine questions"
        for q in questions:
            assert q.get("question_key"), f"{item['item_code']}: question_key fehlt"
            assert q.get("prompt"), (
                f"{item['item_code']}/{q.get('question_key')}: prompt fehlt"
            )
            key = (item["item_code"], q["question_key"])
            assert key not in seen_keys, f"Doppelter question_key {key}"
            seen_keys.add(key)
            opts = q.get("options", [])
            assert len(opts) >= 1, f"{key}: Frage braucht >= 1 Option"


def test_input_kinds_valid(items: list[dict]):
    for item_code, q in _iter_questions(items):
        ik = q.get("input_kind", "single")
        assert ik in _VALID_INPUT_KINDS, (
            f"{item_code}/{q['question_key']}: input_kind {ik!r} ungueltig"
        )


def test_option_keys_unique_per_question(items: list[dict]):
    for item_code, q in _iter_questions(items):
        keys = [o["option_key"] for o in q.get("options", [])]
        assert len(keys) == len(set(keys)), (
            f"{item_code}/{q['question_key']}: doppelte option_keys {keys}"
        )


def test_all_signals_valid(items: list[dict]):
    for item_code, qkey, opt in _iter_options(items):
        sig = opt.get("signal")
        assert sig in _VALID_SIGNALS, (
            f"{item_code}/{qkey}/{opt.get('option_key')}: signal {sig!r} ungueltig"
        )


def test_action_kinds_valid_and_target_not_empty(items: list[dict]):
    """Jede Aktion hat gueltigen kind und nicht-leeres target."""
    for item_code, qkey, opt in _iter_options(items):
        for act in opt.get("actions", []) or []:
            kind = act.get("kind")
            assert kind in _VALID_ACTION_KINDS, (
                f"{item_code}/{qkey}/{opt['option_key']}: action_kind {kind!r} ungueltig"
            )
            assert (act.get("target") or "").strip(), (
                f"{item_code}/{qkey}/{opt['option_key']}: Aktion ohne target"
            )


def test_all_targets_max_120_chars(items: list[dict]):
    """Jedes action.target darf maximal 120 Zeichen lang sein."""
    offenders: list[str] = []
    for item_code, qkey, opt in _iter_options(items):
        for act in opt.get("actions", []) or []:
            target = act.get("target", "")
            if len(target) > _MAX_TARGET_LEN:
                offenders.append(
                    f"{item_code}/{qkey}/{opt['option_key']}: "
                    f"target {len(target)} Zeichen > {_MAX_TARGET_LEN}: {target!r}"
                )
    assert not offenders, "Targets zu lang:\n" + "\n".join(offenders)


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
    """Jede Luecke-Option (signal offen) traegt eine Folge-Aktion."""
    for item_code, qkey, opt in _iter_options(items):
        if opt.get("signal") == "offen":
            actions = opt.get("actions") or []
            assert actions, (
                f"{item_code}/{qkey}/{opt['option_key']}: "
                "offene Luecke-Option ohne Aktion (muss neutral + handlungsfuehrend sein)"
            )


def test_at_most_one_default_nz_per_question(items: list[dict]):
    """Maximal eine is_default_nz-Option je Frage."""
    for item_code, q in _iter_questions(items):
        defaults = [o for o in q.get("options", []) if o.get("is_default_nz")]
        assert len(defaults) <= 1, (
            f"{item_code}/{q['question_key']}: "
            f"mehr als eine is_default_nz-Option ({len(defaults)})"
        )


def test_no_normative_labels_without_anchor(items: list[dict]):
    """QB3/1b-Kernpflicht: keine „geeignet"/„konform"-Labels ohne objektiven Anker.

    Persona-Befunde (Aydin: QB3.1.1/QB3.3.4; Pohl-Analogie fuer QB3.2.2):
    Normativ-undefinierte Optionen sind durch Nachweis-/Datums-Optionen ersetzt.
    """
    offenders: list[str] = []
    for item_code, qkey, opt in _iter_options(items):
        label = (opt.get("label") or "").lower()
        if any(term in label for term in _FORBIDDEN_LABEL_TERMS):
            if not any(anchor in label for anchor in _ANCHOR_TERMS):
                offenders.append(
                    f"{item_code}/{qkey}/{opt['option_key']}: {opt.get('label')!r}"
                )
    assert not offenders, (
        "Normativ-undefinierte Optionslabels ohne Nachweis-/Datums-Anker:\n"
        + "\n".join(offenders)
    )


def test_no_normative_prompts_without_anchor(items: list[dict]):
    """Auch Frage-Prompts duerfen kein „geeignet?"/„konform?"-Muster tragen."""
    pattern = re.compile(r"(geeignet|konform)\s*\??", re.IGNORECASE)
    offenders = [
        f"{item_code}/{q['question_key']}: {q['prompt']!r}"
        for item_code, q in _iter_questions(items)
        if pattern.search(q.get("prompt", ""))
    ]
    assert not offenders, (
        "Prompts mit normativ-undefiniertem Wording:\n" + "\n".join(offenders)
    )


def test_qb3_3_4_uses_nachweisbar_not_subjective_time(items: list[dict]):
    """QB3.3.4-Spezialtest: Persona-Befund Aydin — kein „genuegend Zeit" o.ae.

    Die Frage muss auf Stellenbeschreibung/Dienstplan (dokumentierbar) abzielen,
    nicht auf subjektive Zeitwahrnehmung.
    """
    item_334 = next(
        (it for it in items if it["item_code"] == "QB3.3.4"), None
    )
    assert item_334 is not None, "QB3.3.4 fehlt"

    forbidden_pattern = re.compile(
        r"gen[uü]gend\s+zeit|ausreichend\s+zeit|hinreichend\s+zeit",
        re.IGNORECASE,
    )
    for q in item_334["questions"]:
        blob = q.get("prompt", "") + " " + (q.get("help_text") or "")
        for opt in q.get("options", []):
            blob += " " + opt.get("label", "")
        assert not forbidden_pattern.search(blob), (
            f"QB3.3.4/{q['question_key']}: Prompt/Optionen enthalten subjektive "
            f"Zeitformulierung — durch Stellenbeschreibungs-Nachweis ersetzen"
        )


def test_qb3_1_1_uses_instrument_selection_not_geeignet(items: list[dict]):
    """QB3.1.1-Spezialtest: Persona-Befund Aydin — „geeignet" durch konkrete
    Instrumente (Fallbesprechung/Audit/Kennzahlen) ersetzt.

    Die Frage muss mindestens eines der konkreten Instrumente nennen.
    """
    item_311 = next(
        (it for it in items if it["item_code"] == "QB3.1.1"), None
    )
    assert item_311 is not None, "QB3.1.1 fehlt"

    instrument_terms = ("fallbesprechung", "audit", "begehung", "kennzahl", "beschwerd")
    for q in item_311["questions"]:
        combined = " ".join(
            [q.get("prompt", ""), q.get("help_text") or ""]
            + [o.get("label", "") for o in q.get("options", [])]
        ).lower()
        if any(term in combined for term in instrument_terms):
            return  # mindestens eine Frage nennt konkrete Instrumente — ok
    pytest.fail(
        "QB3.1.1: Kein konkretes QM-Instrument (Fallbesprechung/Audit/Begehung/Kennzahl) "
        "in Prompts oder Optionen gefunden — normativ-undefiniertes 'geeignet' nicht ersetzt"
    )


def test_qb3_2_2_uses_date_anchor_not_konform(items: list[dict]):
    """QB3.2.2-Spezialtest: KRINKO-Frage muss Datum-Anker tragen (<=12 Monate).

    Pohl-Analogie (QB5.2.2 -> QB3.2.2): statt „konform mit KRINKO ja/nein"
    muss ein Datum-Anker (12-Monate-Frist) in Prompt, help_text oder Optionen
    erkennbar sein.
    """
    item_322 = next(
        (it for it in items if it["item_code"] == "QB3.2.2"), None
    )
    assert item_322 is not None, "QB3.2.2 fehlt"

    date_terms = ("12 monate", "12-monate", "jaehr", "datum", "geprueft", "aktualisiert")
    for q in item_322["questions"]:
        combined = " ".join(
            [q.get("prompt", ""), q.get("help_text") or ""]
            + [o.get("label", "") for o in q.get("options", [])]
        ).lower()
        if any(term in combined for term in date_terms):
            return
    pytest.fail(
        "QB3.2.2: Kein Datum-Anker (12-Monate-Frist / 'jaehrlich' / 'geprueft' / "
        "'aktualisiert') gefunden — normativ-undefiniertes 'KRINKO-konform' nicht ersetzt"
    )
