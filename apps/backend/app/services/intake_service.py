"""Intake-Service — assembliert den Bestandsaufnahme-Katalog, speichert Antworten
(mit abgeleitetem Signal) und leitet daraus den Plan ab (derive()).

Additiv: nutzt readiness_engine für die Signal-Logik, berührt aber NICHT den
bestehenden A/B/C/D-Score (readiness_service). Ein checklist_item ohne
intake_questions bleibt „Legacy" und erscheint hier nicht.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.repositories import (
    checklist_repository,
    intake_repository,
    readiness_repository,
)
from app.repositories.organization_repository import get_organization_by_id
from app.services import audit_service, readiness_engine as eng


def _scorable_for_typ(bewertungstyp: str) -> bool:
    """freitext-Aspekte (z. B. QB4/1a) sind beschreibend → nie eine Lücke."""
    return bewertungstyp != "freitext"


def _filtered_tree(db: Session, org_id: int, version_id: int) -> list:
    """Katalogbaum der Version, AKI/pHKP nach Org-Leistungsspektrum gefiltert
    (konsistent zur Readiness-Anzeige — nicht angebotene Spezialfragen raus)."""
    tree = checklist_repository.get_tree(db, version_id)
    org = get_organization_by_id(db, org_id)
    if org is not None:
        tree = checklist_repository.filter_tree_for_org(tree, org)
    return tree


def build_catalog(db: Session, org_id: int, assessment) -> dict[str, Any]:
    """Baut den Intake-Katalog (QB → Items mit Fragen) + die Antworten der Org.

    Nur Items MIT intake_questions erscheinen (migrierte Items). Optionen tragen
    ihre Folge-Aktionen mit (für die „C/D → Vorlage"-CTAs im Frontend).
    """
    tree = _filtered_tree(db, org_id, assessment.version_id)

    # Item-Metadaten + Reihenfolge je QB aus dem Katalogbaum.
    item_meta: dict[int, dict[str, Any]] = {}
    qb_order: list[str] = []
    qb_info: dict[str, dict[str, Any]] = {}
    for aspect in tree:
        qb_key = aspect.qb_key
        typ = getattr(aspect, "bewertungstyp", "ABCD") or "ABCD"
        if qb_key not in qb_info:
            qb_order.append(qb_key)
            qb_info[qb_key] = {
                "qb_key": qb_key,
                "qb_title": aspect.qb_title,
                "bewertungstyp": typ,
                "scorable": _scorable_for_typ(typ),
                "items": [],
            }
        for item in aspect._items:
            item_meta[item.id] = {
                "item_id": item.id,
                "item_code": item.item_code,
                "text": item.text,
                "help_text": item.help_text,
                "evidence_hint": item.evidence_hint,
                "qb_key": qb_key,
                "questions": [],
            }

    # Fragen → Optionen → Aktionen für genau diese Items laden (3 Sammel-Queries).
    item_ids = list(item_meta.keys())
    questions = intake_repository.list_questions_for_items(db, item_ids)
    q_ids = [q.id for q in questions]
    options = intake_repository.list_options_for_questions(db, q_ids)
    o_ids = [o.id for o in options]
    actions = intake_repository.list_actions_for_options(db, o_ids)

    actions_by_option: dict[int, list] = {}
    for a in actions:
        actions_by_option.setdefault(a.option_id, []).append(a)

    options_by_question: dict[int, list[dict[str, Any]]] = {}
    for o in options:
        options_by_question.setdefault(o.question_id, []).append({
            "id": o.id,
            "option_key": o.option_key,
            "label": o.label,
            "signal": o.signal,
            "sort_order": o.sort_order,
            "is_default_nz": o.is_default_nz,
            "helptext": o.helptext,
            "actions": [
                {"action_kind": a.action_kind, "target": a.target}
                for a in actions_by_option.get(o.id, [])
            ],
        })

    total_question_count = 0
    for q in questions:
        meta = item_meta.get(q.item_id)
        if meta is None:
            continue  # Frage gehört zu gefiltertem (z. B. AKI-)Item → überspringen
        total_question_count += 1
        meta["questions"].append({
            "id": q.id,
            "item_id": q.item_id,
            "question_key": q.question_key,
            "prompt": q.prompt,
            "help_text": q.help_text,
            "input_kind": q.input_kind,
            "sort_order": q.sort_order,
            "fact_key": q.fact_key,
            "required": q.required,
            "options": options_by_question.get(q.id, []),
        })

    # Nur migrierte Items (mit ≥1 Frage) je QB einhängen.
    migrated_item_count = 0
    for item_id, meta in item_meta.items():
        if not meta["questions"]:
            continue
        migrated_item_count += 1
        qb_info[meta["qb_key"]]["items"].append({
            "item_id": meta["item_id"],
            "item_code": meta["item_code"],
            "text": meta["text"],
            "help_text": meta["help_text"],
            "evidence_hint": meta["evidence_hint"],
            "questions": meta["questions"],
        })

    qbs = [qb_info[k] for k in qb_order if qb_info[k]["items"]]

    responses = intake_repository.list_responses(db, org_id, assessment.id)

    return {
        "assessment_id": assessment.id,
        "pruefteil": _pruefteil_of(db, org_id),
        "qbs": qbs,
        "responses": responses,
        "migrated_item_count": migrated_item_count,
        "total_question_count": total_question_count,
    }


def _pruefteil_of(db: Session, org_id: int) -> str:
    org = get_organization_by_id(db, org_id)
    return getattr(org, "pruefteil", "1a") if org else "1a"


def _signals_for_options(db: Session, question_id: int, option_ids: list[int]) -> list[str]:
    """Signale der gewählten Optionen (nur solche, die wirklich zur Frage gehören)."""
    opts = intake_repository.list_options_for_question(db, question_id)
    by_id = {o.id: o.signal for o in opts}
    return [by_id[i] for i in option_ids if i in by_id]


def save_response(
    db: Session,
    *,
    org_id: int,
    assessment,
    question,
    selected_option_ids: list[int],
    scale_value: int | None,
    freetext: str | None,
    user_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
):
    """Speichert/aktualisiert eine Intake-Antwort und cached das Aggregat-Signal.

    Das Signal wird vom SYSTEM aus den gewählten Optionen abgeleitet (nicht vom
    Nutzer benotet). Schreibt KEINEN readiness_answer (kein Score-Eingriff).
    """
    signals = _signals_for_options(db, question.id, selected_option_ids)
    derived_signal = eng.aggregate_signals(signals) if signals else None

    response = intake_repository.upsert_response(
        db,
        org_id=org_id,
        assessment_id=assessment.id,
        question_id=question.id,
        selected_option_ids=selected_option_ids,
        scale_value=scale_value,
        freetext=freetext,
        derived_signal=derived_signal,
        user_id=user_id,
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=org_id,
        action="intake.response",
        entity_type="intake_response",
        entity_id=response.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"question_id": question.id, "signal": derived_signal},
    )
    return response


def build_plan(db: Session, org_id: int, assessment) -> dict[str, Any]:
    """Leitet den Plan (Stärken + Maßnahmen) aus den Intake-Antworten ab.

    Aggregiert je migriertem Item die Signale aller gewählten Optionen über alle
    seine Fragen, hängt die Folge-Aktionen (Vorlage/Prozess/Nachweis) der
    Lücken-/Teil-Optionen an und ruft readiness_engine.derive().
    """
    tree = _filtered_tree(db, org_id, assessment.version_id)

    # item_id → (qb_key, scorable, text)
    item_ctx: dict[int, tuple[str, bool, str]] = {}
    for aspect in tree:
        typ = getattr(aspect, "bewertungstyp", "ABCD") or "ABCD"
        scorable = _scorable_for_typ(typ)
        for item in aspect._items:
            item_ctx[item.id] = (aspect.qb_key, scorable, item.text)

    item_ids = list(item_ctx.keys())
    questions = intake_repository.list_questions_for_items(db, item_ids)
    question_to_item = {q.id: q.item_id for q in questions}
    migrated_item_ids = {q.item_id for q in questions}

    # Optionen (id → (signal, actions)) für die Wirkung der gewählten Antworten.
    q_ids = [q.id for q in questions]
    options = intake_repository.list_options_for_questions(db, q_ids)
    o_ids = [o.id for o in options]
    actions = intake_repository.list_actions_for_options(db, o_ids)
    actions_by_option: dict[int, list] = {}
    for a in actions:
        actions_by_option.setdefault(a.option_id, []).append(a)
    option_meta = {
        o.id: (o.signal, actions_by_option.get(o.id, [])) for o in options
    }

    responses = intake_repository.list_responses(db, org_id, assessment.id)

    # Je Item: gewählte Signale sammeln + Aktionen der Lücken-/Teil-Optionen.
    signals_by_item: dict[int, list[str]] = {iid: [] for iid in migrated_item_ids}
    actions_by_item: dict[int, list[eng.ItemAction]] = {iid: [] for iid in migrated_item_ids}
    answered_questions = 0
    for r in responses:
        item_id = question_to_item.get(r.question_id)
        if item_id is None:
            continue  # Antwort auf gefilterte/fremde Frage
        if r.selected_option_ids:
            answered_questions += 1
        for oid in (r.selected_option_ids or []):
            meta = option_meta.get(oid)
            if meta is None:
                continue
            signal, opt_actions = meta
            signals_by_item[item_id].append(signal)
            if signal in (eng.OFFEN, eng.TEIL):
                for a in opt_actions:
                    act = eng.ItemAction(kind=a.action_kind, target=a.target)
                    if act not in actions_by_item[item_id]:
                        actions_by_item[item_id].append(act)

    derived_items: list[eng.DerivedItem] = []
    for iid in migrated_item_ids:
        qb_key, scorable, text = item_ctx[iid]
        readiness = eng.item_from_options(signals_by_item[iid], scorable=scorable)
        # item_code aus dem Baum nachschlagen (für die Anzeige).
        derived_items.append(eng.DerivedItem(
            item_code=_item_code(tree, iid),
            qb_key=qb_key,
            readiness=readiness,
            text=text,
            actions=tuple(actions_by_item[iid]),
        ))

    result = eng.derive(derived_items)

    return {
        "assessment_id": assessment.id,
        "qb_ampeln": result.qb_ampeln,
        "overall_ampel": result.overall_ampel,
        "massnahmen": [
            {
                "item_code": m.item_code,
                "qb_key": m.qb_key,
                "text": m.text,
                "prioritaet": m.prioritaet,
                "actions": [
                    {"action_kind": a.kind, "target": a.target} for a in m.actions
                ],
            }
            for m in result.massnahmen
        ],
        "staerken": result.staerken,
        "answered_questions": answered_questions,
        "total_questions": len(questions),
    }


def _item_code(tree: list, item_id: int) -> str:
    for aspect in tree:
        for item in aspect._items:
            if item.id == item_id:
                return item.item_code
    return str(item_id)
