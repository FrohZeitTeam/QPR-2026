"""Readiness-Service — Kernlogik für QPR-Readiness-Check.

Enthält:
- compute_scores(): reine Funktion, kein DB/IO, unit-testbar.
- build_assessment_detail(): lädt Katalogbaum + Antworten, ruft compute_scores.
- build_gaps(): Items mit Handlungsbedarf (offen/teilweise/fehlend).
- Audit-Calls bei Mutationen.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.repositories import checklist_repository, readiness_repository
from app.services import audit_service

# Gewichte je Status
_WEIGHTS: dict[str, float] = {
    "erfuellt": 1.0,
    "teilweise": 0.5,
    "offen": 0.0,
}
_EXCLUDED_STATUS = "nicht_zutreffend"


def _ampel(score: float) -> str:
    if score >= settings.readiness_green_threshold:
        return "gruen"
    if score >= settings.readiness_yellow_threshold:
        return "gelb"
    return "rot"


def compute_scores(
    catalog_tree: list,  # list of ChecklistAspect objects with ._items
    answers_by_item_id: dict[int, str],  # item_id → status string
) -> dict[str, Any]:
    """Berechnet QB-Scores und Gesamt-Score.

    Args:
        catalog_tree:       Liste von Aspekt-Objekten (mit ._items Attribut).
        answers_by_item_id: Mapping item_id → status-String.

    Returns:
        dict mit:
          - qb_scores: {qb_key: {"score": float|None, "ampel": str, "items_total": int,
                                  "items_answered": int, "items_excluded": int}}
          - overall_score: float | None
          - overall_ampel: str
          - total_items: int
          - total_answered: int
          - total_excluded: int
    """
    # Sammle Items nach QB
    qbs: dict[str, list] = {}
    for aspect in catalog_tree:
        key = aspect.qb_key
        if key not in qbs:
            qbs[key] = []
        for item in aspect._items:
            qbs[key].append(item)

    qb_scores: dict[str, dict[str, Any]] = {}
    overall_weight_sum = 0.0
    overall_denom = 0
    total_items = 0
    total_answered = 0
    total_excluded = 0

    for qb_key, items in qbs.items():
        weight_sum = 0.0
        denom = 0
        answered = 0
        excluded = 0

        for item in items:
            total_items += 1
            status = answers_by_item_id.get(item.id)

            if status == _EXCLUDED_STATUS:
                excluded += 1
                total_excluded += 1
                continue  # nicht im Nenner

            # offen (kein Status) oder bekannter Status
            if status is not None:
                answered += 1
                total_answered += 1
                weight = _WEIGHTS.get(status, 0.0)
            else:
                # Items ohne Antwort = offen (0.0), aber im Nenner
                weight = 0.0

            weight_sum += weight
            denom += 1

        if denom == 0:
            # Alle Items nicht zutreffend
            qb_scores[qb_key] = {
                "score": None,
                "ampel": "n/a",
                "items_total": len(items),
                "items_answered": answered,
                "items_excluded": excluded,
            }
        else:
            score = weight_sum / denom
            qb_scores[qb_key] = {
                "score": round(score, 4),
                "ampel": _ampel(score),
                "items_total": len(items),
                "items_answered": answered,
                "items_excluded": excluded,
            }
            overall_weight_sum += weight_sum
            overall_denom += denom

    if overall_denom == 0:
        overall_score = None
        overall_ampel = "n/a"
    else:
        overall_score = round(overall_weight_sum / overall_denom, 4)
        overall_ampel = _ampel(overall_score)

    return {
        "qb_scores": qb_scores,
        "overall_score": overall_score,
        "overall_ampel": overall_ampel,
        "total_items": total_items,
        "total_answered": total_answered,
        "total_excluded": total_excluded,
    }


def build_assessment_detail(
    db: Session,
    org_id: int,
    assessment_id: int,
) -> dict[str, Any] | None:
    """Lädt Assessment + Katalogbaum + Antworten, berechnet Scores.

    Gibt None zurück wenn Assessment nicht gefunden / falsche Org.
    """
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        return None

    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    answers_by_item_id = {a.item_id: a.status for a in answers}

    scores = compute_scores(catalog_tree, answers_by_item_id)
    return {
        "assessment": assessment,
        "scores": scores,
        "answers": answers,
    }


def build_gaps(
    db: Session,
    org_id: int,
    assessment_id: int,
) -> dict[str, Any] | None:
    """Liefert Items mit Handlungsbedarf (offen/teilweise/ohne Antwort).

    Gibt None zurück wenn Assessment nicht gefunden.
    """
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        return None

    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    answers_by_item_id = {a.item_id: a.status for a in answers}
    answers_map = {a.item_id: a for a in answers}

    gaps_by_qb: dict[str, list[dict[str, Any]]] = {}

    for aspect in catalog_tree:
        qb_key = aspect.qb_key
        for item in aspect._items:
            status = answers_by_item_id.get(item.id)
            # Lücke: offen, teilweise oder keine Antwort (nicht "erfuellt", nicht "nicht_zutreffend")
            if status in ("offen", "teilweise") or status is None:
                if qb_key not in gaps_by_qb:
                    gaps_by_qb[qb_key] = []
                answer = answers_map.get(item.id)
                gaps_by_qb[qb_key].append({
                    "item_id": item.id,
                    "item_code": item.item_code,
                    "text": item.text,
                    "evidence_hint": item.evidence_hint,
                    "status": status or "offen",
                    "note": answer.note if answer else None,
                    "aspect_code": aspect.aspect_code,
                    "aspect_title": aspect.aspect_title,
                    "answer_id": answer.id if answer else None,
                })

    return {
        "assessment_id": assessment_id,
        "gaps_by_qb": gaps_by_qb,
        "total_gaps": sum(len(v) for v in gaps_by_qb.values()),
    }


# ─── Mutation-Helpers mit Audit ──────────────────────────────────────────────


def create_assessment(
    db: Session,
    *,
    org_id: int,
    version_id: int,
    title: str | None,
    user_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple["ReadinessAssessment", bool]:
    """Erstellt ein neues Assessment oder gibt das aktive zurück (idempotent).

    Returns:
        (assessment, created) — created=True wenn neu angelegt, False wenn bereits vorhanden.
    """
    from app.models.readiness import ReadinessAssessment  # local import to avoid circular

    existing = readiness_repository.get_active_assessment(db, org_id)
    if existing is not None:
        return existing, False

    assessment = readiness_repository.create_assessment(
        db,
        org_id=org_id,
        version_id=version_id,
        title=title,
        created_by_user_id=user_id,
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=org_id,
        action="readiness.create",
        entity_type="readiness_assessment",
        entity_id=assessment.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"title": title, "version_id": version_id},
    )
    return assessment, True


def upsert_answer(
    db: Session,
    *,
    org_id: int,
    assessment_id: int,
    item_id: int,
    status: str,
    note: str | None,
    user_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> "ReadinessAnswer":
    from app.models.readiness import ReadinessAnswer  # local import

    answer = readiness_repository.upsert_answer(
        db,
        org_id=org_id,
        assessment_id=assessment_id,
        item_id=item_id,
        status=status,
        note=note,
        user_id=user_id,
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=org_id,
        action="readiness.answer",
        entity_type="readiness_answer",
        entity_id=answer.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"item_id": item_id, "status": status},
    )
    return answer


def complete_assessment(
    db: Session,
    *,
    assessment: "ReadinessAssessment",
    user_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> "ReadinessAssessment":
    from app.models.readiness import ReadinessAssessment  # local import

    assessment = readiness_repository.update_assessment(
        db,
        assessment,
        status="completed",
        completed_at=datetime.utcnow(),
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=assessment.org_id,
        action="readiness.complete",
        entity_type="readiness_assessment",
        entity_id=assessment.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return assessment
