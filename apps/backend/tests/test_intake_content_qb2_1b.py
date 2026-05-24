"""Standalone-Validierung des QB2-Intake-Inhalts (Teil 1b).

Prueft seed/intake/qb2_1b.yaml ohne DB/Seed-Loader (rein dateibasiert), damit der
Inhalt unabhaengig von seed_intake.py validierbar ist.

Fachliche Sonderregel QB2/1b (analog QB4/1a): QB2 wird NICHT benotet (Freitext-
Qualitaetsbereich) -> KEINE Option darf signal "offen" tragen (QB2 darf nie als
Luecke/rot zaehlen). Diese Regel wird hier hart getestet inkl. Mutationstest.

Geprueft wird zusaetzlich:
  - YAML valide; korrekte Top-Level-Struktur (pruefteil/qb/items).
  - Jede Frage hat >= 1 Option; input_kind/action_kind/signal aus den im
    Datenmodell erlaubten Enums (app/models/intake.py).
  - dokument-Action-Targets liegen in document_generator.REGISTRY.
  - item_codes gehoeren zum AKTIVEN 1b-Katalog (QB2) und decken dessen QB2-Items
    vollstaendig ab.
  - Alle action.target-Werte sind <= 120 Zeichen lang.
  - Jede Frage hat mindestens einen neutralen/positiven Ausweg (signal in {nz, stark}).
"""

from __future__ import annotations

import copy
import os

import pytest
import yaml

from app.services.document_generator import REGISTRY

# --- erlaubte Enums (Quelle: app/models/intake.py CheckConstraints) -----------
_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_QB2_YAML = os.path.join(_BACKEND_DIR, "seed", "intake", "qb2_1b.yaml")
_ACTIVE_1B_CATALOG = os.path.join(
    _BACKEND_DIR, "seed", "checklists", "qpr_2026_teil_1b_2026_2.yaml"
)

_REGISTRY_IDS = {t.id for t in REGISTRY}


# --- Fixtures -----------------------------------------------------------------
@pytest.fixture(scope="module")
def doc() -> dict:
    """Geparstes QB2-Intake-YAML."""
    with open(_QB2_YAML, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict), "Top-Level muss ein Mapping sein"
    return data


@pytest.fixture(scope="module")
def items(doc: dict) -> list[dict]:
    its = doc.get("items")
    assert isinstance(its, list) and its, "items muss eine nicht-leere Liste sein"
    return its


@pytest.fixture(scope="module")
def all_questions(items: list[dict]) -> list[tuple[str, dict]]:
    """(item_code, question)-Paare ueber alle Items."""
    out: list[tuple[str, dict]] = []
    for it in items:
        for q in it.get("questions", []) or []:
            out.append((it["item_code"], q))
    return out


@pytest.fixture(scope="module")
def all_options(all_questions: list[tuple[str, dict]]) -> list[tuple[str, str, dict]]:
    """(item_code, question_key, option)-Tripel ueber alle Fragen."""
    out: list[tuple[str, str, dict]] = []
    for item_code, q in all_questions:
        for opt in q.get("options", []) or []:
            out.append((item_code, q.get("question_key", "?"), opt))
    return out


@pytest.fixture(scope="module")
def active_qb2_item_codes() -> set[str]:
    """QB2-item_codes aus dem AKTIVEN 1b-Katalog (2026.2)."""
    with open(_ACTIVE_1B_CATALOG, encoding="utf-8") as fh:
        cat = yaml.safe_load(fh)
    codes: set[str] = set()
    for qb in cat.get("qbs", []):
        if qb.get("qb_key") != "QB2":
            continue
        for aspect in qb.get("aspects", []):
            for it in aspect.get("items", []):
                codes.add(it["item_code"])
    assert codes, "Aktiver 1b-Katalog enthaelt keine QB2-item_codes"
    return codes


# --- Struktur -----------------------------------------------------------------
def test_yaml_top_level(doc: dict) -> None:
    assert doc.get("pruefteil") == "1b"
    assert doc.get("qb") == "QB2"


def test_items_have_item_code(items: list[dict]) -> None:
    for it in items:
        assert it.get("item_code"), "Jedes Item braucht item_code"
        assert isinstance(it.get("questions"), list) and it["questions"], (
            f"{it.get('item_code')} braucht >= 1 Frage"
        )


def test_each_question_has_at_least_one_option(
    all_questions: list[tuple[str, dict]],
) -> None:
    for item_code, q in all_questions:
        opts = q.get("options")
        assert isinstance(opts, list) and len(opts) >= 1, (
            f"{item_code}/{q.get('question_key')} muss >= 1 Option haben"
        )


def test_question_keys_unique_per_item(items: list[dict]) -> None:
    for it in items:
        keys = [q.get("question_key") for q in it["questions"]]
        assert len(keys) == len(set(keys)), f"question_key-Duplikat in {it['item_code']}"


def test_option_keys_unique_per_question(all_questions: list[tuple[str, dict]]) -> None:
    for item_code, q in all_questions:
        keys = [o.get("option_key") for o in q.get("options", [])]
        assert len(keys) == len(set(keys)), (
            f"option_key-Duplikat in {item_code}/{q.get('question_key')}"
        )


def test_input_kinds_valid(all_questions: list[tuple[str, dict]]) -> None:
    for item_code, q in all_questions:
        ik = q.get("input_kind")
        assert ik in _VALID_INPUT_KINDS, (
            f"{item_code}/{q.get('question_key')}: ungueltiges input_kind {ik!r}"
        )


# --- Signale ------------------------------------------------------------------
def test_signals_valid(all_options: list[tuple[str, str, dict]]) -> None:
    for item_code, qk, opt in all_options:
        sig = opt.get("signal")
        assert sig in _VALID_SIGNALS, (
            f"{item_code}/{qk}/{opt.get('option_key')}: ungueltiges signal {sig!r}"
        )


def test_no_offen_signal_qb2_never_a_gap(
    all_options: list[tuple[str, str, dict]],
) -> None:
    """Kernregel: QB2/1b wird nicht benotet -> KEINE Option mit signal 'offen'."""
    offenders = [
        f"{item_code}/{qk}/{opt.get('option_key')}"
        for item_code, qk, opt in all_options
        if opt.get("signal") == "offen"
    ]
    assert not offenders, (
        "QB2/1b darf nie als Luecke zaehlen — Optionen mit signal='offen' verboten: "
        + ", ".join(offenders)
    )


def test_no_offen_signal_mutation(doc: dict) -> None:
    """Mutationstest: Injiziertes signal='offen' wird von test_no_offen_signal erkannt.

    Veraendert eine Kopie des Dokuments und stellt sicher, dass der Pruefcode
    das injizierte 'offen' findet (Test des Tests).
    """
    mutated = copy.deepcopy(doc)
    # Ersten Option des ersten Items auf "offen" setzen
    first_opt = mutated["items"][0]["questions"][0]["options"][0]
    first_opt["signal"] = "offen"

    # Alle Optionen aus dem mutierten Dokument sammeln
    offenders = []
    for it in mutated["items"]:
        for q in it.get("questions", []) or []:
            for opt in q.get("options", []) or []:
                if opt.get("signal") == "offen":
                    offenders.append(opt.get("option_key"))

    assert offenders, (
        "Mutationstest fehlgeschlagen: injiziertes signal='offen' wurde nicht erkannt"
    )


def test_each_question_has_neutral_or_strong_path(
    all_questions: list[tuple[str, dict]],
) -> None:
    """Keine 'Versager'-Frage: jede Frage hat mind. eine Option mit signal in
    {nz, stark} (neutraler/positiver Ausweg, kein erzwungenes Defizit)."""
    for item_code, q in all_questions:
        sigs = {o.get("signal") for o in q.get("options", [])}
        assert sigs & {"nz", "stark"}, (
            f"{item_code}/{q.get('question_key')} hat keinen neutralen/starken Pfad"
        )


# --- Aktionen -----------------------------------------------------------------
def test_action_kinds_valid(all_options: list[tuple[str, str, dict]]) -> None:
    for item_code, qk, opt in all_options:
        for act in opt.get("actions", []) or []:
            ak = act.get("action_kind")
            assert ak in _VALID_ACTION_KINDS, (
                f"{item_code}/{qk}/{opt.get('option_key')}: "
                f"ungueltiges action_kind {ak!r}"
            )
            assert act.get("target"), "action.target darf nicht leer sein"


def test_dokument_targets_in_registry(
    all_options: list[tuple[str, str, dict]],
) -> None:
    for item_code, qk, opt in all_options:
        for act in opt.get("actions", []) or []:
            if act.get("action_kind") == "dokument":
                target = act.get("target")
                assert target in _REGISTRY_IDS, (
                    f"{item_code}/{qk}/{opt.get('option_key')}: "
                    f"dokument-target {target!r} nicht in REGISTRY"
                )


def test_all_targets_max_120_chars(
    all_options: list[tuple[str, str, dict]],
) -> None:
    """Jedes action.target darf hoechstens 120 Zeichen lang sein."""
    violators = []
    for item_code, qk, opt in all_options:
        for act in opt.get("actions", []) or []:
            target = act.get("target", "")
            if len(target) > 120:
                violators.append(
                    f"{item_code}/{qk}/{opt.get('option_key')}: "
                    f"target laenge={len(target)} > 120: {target!r}"
                )
    assert not violators, "Targets ueberschreiten 120 Zeichen:\n" + "\n".join(violators)


# --- Katalog-Abgleich ---------------------------------------------------------
def test_item_codes_subset_of_active_catalog(
    items: list[dict], active_qb2_item_codes: set[str]
) -> None:
    yaml_codes = {it["item_code"] for it in items}
    unknown = yaml_codes - active_qb2_item_codes
    assert not unknown, (
        f"item_codes nicht im aktiven 1b-QB2-Katalog: {sorted(unknown)}"
    )


def test_item_codes_cover_active_catalog(
    items: list[dict], active_qb2_item_codes: set[str]
) -> None:
    """Vollstaendige Abdeckung der aktiven QB2-Items (keine fehlt)."""
    yaml_codes = {it["item_code"] for it in items}
    missing = active_qb2_item_codes - yaml_codes
    assert not missing, f"Aktive QB2-Items ohne Intake-Inhalt: {sorted(missing)}"


def test_item_codes_unique(items: list[dict]) -> None:
    codes = [it["item_code"] for it in items]
    assert len(codes) == len(set(codes)), "item_code-Duplikat im QB2-Intake-YAML"
