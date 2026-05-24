"""Idempotenter Seed-Loader für den Intake (objektive Bestandsaufnahme).

Lädt alle intake-YAMLs (seed/intake/*.yaml — QB1–QB5 Teil 1a, künftig 1b) und
schreibt intake_questions → intake_options → intake_option_actions.

Bindung an den Katalog
----------------------
Jeder YAML-Block trägt einen ``item_code`` (z. B. "QB1.2.2"). Der Loader löst
ihn über die AKTIVE Katalogversion des jeweiligen Prüfteils zu
``checklist_items.id`` auf (get_active_version + Item-Lookup). Existiert für
den Prüfteil keine aktive Version oder ist ein item_code dort nicht vorhanden,
wird der Block mit Warnung übersprungen (kein Fehler) — der Katalog muss also
ZUERST geseedet sein (seed_checklists.seed_from_files).

Idempotenz
----------
Respektiert die UNIQUE-Constraints des Schemas:
  - intake_questions     (item_id, question_key)
  - intake_options       (question_id, option_key)
  - intake_option_actions (kein UNIQUE → wir deduplizieren über
                           (option_id, action_kind, target))
Ein erneuter Lauf legt nichts doppelt an; vorhandene Zeilen werden gefunden
und wiederverwendet (kein Update der Inhalte — Seed ist „create if absent").

Validierung
-----------
``dokument:<target>``-Aktionen müssen auf eine existierende Template-ID in
document_generator.REGISTRY zeigen. Unbekannte Targets werden NICHT angelegt;
sie werden gesammelt und (wenn ``strict``) als ValueError gemeldet, sonst nur
gewarnt und übersprungen.

Ausführen:
    python -m seed.seed_intake
"""

from __future__ import annotations

import glob
import os
import warnings

import yaml
from sqlalchemy.orm import Session

from app.models.checklist import ChecklistAspect, ChecklistItem
from app.models.intake import IntakeOption, IntakeOptionAction, IntakeQuestion
from app.repositories.checklist_repository import get_active_version
from app.services.document_generator import REGISTRY

_DEFAULT_YAML_DIR = os.path.join(os.path.dirname(__file__), "intake")


def _default_files() -> list[str]:
    """Alle Intake-YAMLs (qb1_1a … qb5_1a, künftig 1b) deterministisch sortiert.

    Glob statt fester Liste: ein neuer QB-/Prüfteil-Inhalt wird automatisch
    mitgeseedet, sobald die Datei in seed/intake/ liegt — kein Code-Edit nötig.
    """
    return sorted(glob.glob(os.path.join(_DEFAULT_YAML_DIR, "*.yaml")))

# Gültige Template-IDs für dokument:-Aktionen (lose Referenz auf die Registry).
_VALID_TEMPLATE_IDS: set[str] = {t.id for t in REGISTRY}

_VALID_SIGNALS = {"stark", "teil", "offen", "nz"}
_VALID_INPUT_KINDS = {"single", "multi", "scale", "freetext_struct"}
_VALID_ACTION_KINDS = {"dokument", "prozess", "nachweis"}


def seed_intake(
    db: Session,
    paths: list[str] | None = None,
    *,
    strict: bool = False,
) -> dict[str, int]:
    """Seedet QB1-Intake-Daten aus YAML in die DB (idempotent).

    Args:
        db:     Offene SQLAlchemy-Session.
        paths:  Liste von YAML-Pfaden. Default: alle seed/intake/*.yaml.
        strict: Bei True wirft ein unbekanntes dokument:-Target (nicht in
                REGISTRY) bzw. ein fehlender item_code einen ValueError.
                Default False → Warnung + Skip.

    Returns:
        Zähl-Statistik: {"questions", "options", "actions", "skipped_items",
        "skipped_actions"}.
    """
    if paths is None:
        paths = _default_files()

    stats = {
        "questions": 0,
        "options": 0,
        "actions": 0,
        "skipped_items": 0,
        "skipped_actions": 0,
    }
    for path in paths:
        _seed_file(db, path, stats, strict=strict)

    db.commit()
    return stats


def _resolve_item_id(db: Session, pruefteil: str, item_code: str) -> int | None:
    """Löst (pruefteil, item_code) über die AKTIVE Katalogversion zu item.id auf."""
    cv = get_active_version(db, pruefteil)
    if cv is None:
        return None
    row = (
        db.query(ChecklistItem.id)
        .join(ChecklistAspect, ChecklistItem.aspect_id == ChecklistAspect.id)
        .filter(
            ChecklistAspect.version_id == cv.id,
            ChecklistItem.item_code == item_code,
        )
        .first()
    )
    return row[0] if row else None


def _seed_file(
    db: Session, path: str, stats: dict[str, int], *, strict: bool
) -> None:
    """Verarbeitet eine einzelne intake-YAML-Datei."""
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    pruefteil: str = data["pruefteil"]

    for item_data in data.get("items", []):
        item_code: str = item_data["item_code"]
        item_id = _resolve_item_id(db, pruefteil, item_code)
        if item_id is None:
            msg = (
                f"intake-Seed: item_code {item_code!r} (Prüfteil {pruefteil}) "
                f"nicht in der aktiven Katalogversion gefunden — übersprungen. "
                f"Wurde der Katalog (seed_checklists) zuerst geseedet?"
            )
            if strict:
                raise ValueError(msg)
            warnings.warn(msg, stacklevel=2)
            stats["skipped_items"] += 1
            continue

        for q_sort, q_data in enumerate(item_data.get("questions", [])):
            _seed_question(db, item_id, q_sort, q_data, stats, strict=strict)


def _seed_question(
    db: Session,
    item_id: int,
    q_sort: int,
    q_data: dict,
    stats: dict[str, int],
    *,
    strict: bool,
) -> None:
    """Legt eine Frage (idempotent über item_id+question_key) inkl. Optionen an."""
    question_key: str = q_data["question_key"]
    if len(question_key) > 32:  # VARCHAR(32) — Postgres lehnt sonst ab
        warnings.warn(f"intake-Seed: question_key >32 gekürzt: {question_key!r}", stacklevel=2)
        question_key = question_key[:32]
    input_kind: str = q_data.get("input_kind", "single")
    if input_kind not in _VALID_INPUT_KINDS:
        raise ValueError(f"Ungültiger input_kind {input_kind!r} bei {question_key!r}")

    question = (
        db.query(IntakeQuestion)
        .filter(
            IntakeQuestion.item_id == item_id,
            IntakeQuestion.question_key == question_key,
        )
        .one_or_none()
    )
    if question is None:
        question = IntakeQuestion(
            item_id=item_id,
            question_key=question_key,
            prompt=q_data["prompt"],
            help_text=q_data.get("help_text"),
            input_kind=input_kind,
            sort_order=q_sort,
            fact_key=q_data.get("fact_key"),
            required=bool(q_data.get("required", False)),
        )
        db.add(question)
        db.flush()  # id erzeugen
        stats["questions"] += 1

    for o_sort, o_data in enumerate(q_data.get("options", [])):
        _seed_option(db, question.id, o_sort, o_data, stats, strict=strict)


def _seed_option(
    db: Session,
    question_id: int,
    o_sort: int,
    o_data: dict,
    stats: dict[str, int],
    *,
    strict: bool,
) -> None:
    """Legt eine Option (idempotent über question_id+option_key) inkl. Aktionen an."""
    option_key: str = o_data["option_key"]
    if len(option_key) > 40:  # VARCHAR(40) — Postgres lehnt sonst ab
        warnings.warn(f"intake-Seed: option_key >40 gekürzt: {option_key!r}", stacklevel=2)
        option_key = option_key[:40]
    signal: str = o_data["signal"]
    if signal not in _VALID_SIGNALS:
        raise ValueError(
            f"Ungültiges signal {signal!r} bei Option {option_key!r} "
            f"(erlaubt: {sorted(_VALID_SIGNALS)})"
        )

    option = (
        db.query(IntakeOption)
        .filter(
            IntakeOption.question_id == question_id,
            IntakeOption.option_key == option_key,
        )
        .one_or_none()
    )
    if option is None:
        option = IntakeOption(
            question_id=question_id,
            option_key=option_key,
            label=o_data["label"],
            signal=signal,
            sort_order=o_sort,
            is_default_nz=bool(o_data.get("is_default_nz", False)),
            helptext=o_data.get("helptext"),
        )
        db.add(option)
        db.flush()
        stats["options"] += 1

    for a_sort, a_data in enumerate(o_data.get("actions", []) or []):
        _seed_action(db, option.id, a_sort, a_data, stats, strict=strict)


def _seed_action(
    db: Session,
    option_id: int,
    a_sort: int,
    a_data: dict,
    stats: dict[str, int],
    *,
    strict: bool,
) -> None:
    """Legt eine Aktion an; dedupliziert über (option_id, action_kind, target).

    Validiert dokument:-Targets gegen die REGISTRY; unbekannte werden
    übersprungen (oder im strict-Modus als Fehler gemeldet).
    """
    # Schema-Toleranz: Inhalte verwenden teils ``kind:`` (QB1/2/3/5), teils
    # ``action_kind:`` (QB4) — beide akzeptieren, damit kein Block stillschweigend
    # ausfällt.
    action_kind: str = a_data.get("kind") or a_data.get("action_kind")
    target: str = a_data["target"]
    # Defensiv: target ist VARCHAR(120). sqlite ignoriert die Länge, Postgres lehnt
    # sie ab → würde den Seed (und damit den Container-Start) sprengen. Lieber kürzen.
    if target and len(target) > 120:
        warnings.warn(
            f"intake-Seed: target >120 Zeichen, gekürzt: {target[:60]!r}…", stacklevel=2
        )
        target = target[:120]
    if not action_kind or action_kind not in _VALID_ACTION_KINDS:
        raise ValueError(
            f"Ungültiger action_kind {action_kind!r} (erlaubt: {sorted(_VALID_ACTION_KINDS)})"
        )

    if action_kind == "dokument" and target not in _VALID_TEMPLATE_IDS:
        msg = (
            f"intake-Seed: dokument-Target {target!r} ist keine bekannte "
            f"Template-ID (document_generator.REGISTRY) — Aktion übersprungen."
        )
        if strict:
            raise ValueError(msg)
        warnings.warn(msg, stacklevel=2)
        stats["skipped_actions"] += 1
        return

    existing = (
        db.query(IntakeOptionAction.id)
        .filter(
            IntakeOptionAction.option_id == option_id,
            IntakeOptionAction.action_kind == action_kind,
            IntakeOptionAction.target == target,
        )
        .first()
    )
    if existing is not None:
        return

    db.add(
        IntakeOptionAction(
            option_id=option_id,
            action_kind=action_kind,
            target=target,
            sort_order=a_sort,
        )
    )
    db.flush()
    stats["actions"] += 1


if __name__ == "__main__":
    # Standalone-Ausführung: eigene DB-Session erzeugen.
    import app.models  # noqa: F401 — registriert alle Tables am Base.metadata

    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        result = seed_intake(db)
        print(f"Intake-Seed abgeschlossen: {result}")
    finally:
        db.close()
