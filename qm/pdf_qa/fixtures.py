"""Readiness-Assessment + gestreute Antworten als QA-Fixture.

Ziel: ein Assessment je Org, dessen Antworten ALLE Anzeigepfade des Readiness-Reports
füllen — Deckblatt-Verteilung, Statusfarben, Lückenliste und ``negative_folgen``. So
sehen die Vision-Agenten echte Inhalte statt eines (fast) leeren Reports (Defekt D6).
"""

from __future__ import annotations

from itertools import cycle

from sqlalchemy.orm import Session

from app.repositories import checklist_repository, readiness_repository

# Gültige gespeicherte Status je Bewertungstyp.
# Quelle: models.readiness._ANSWER_STATUS (DB-CHECK-Constraint). 'bearbeitet' ist nur
# ein Anzeige-Label und KEIN speicherbarer Wert → freitext nutzt 'erfuellt'.
_STATUS_CYCLE = {
    "ABCD": ["A", "B", "C", "D", "offen", "entfaellt"],
    "binaer": ["ja", "nein", "offen", "tnz"],
    "freitext": ["erfuellt", "offen", "entfaellt"],
}


def create_assessment_with_answers(db: Session, *, org_id: int, pruefteil: str, user_id: int | None) -> int:
    """Legt ein Assessment an und streut Antworten über alle Items. Gibt assessment_id zurück."""
    version = checklist_repository.get_active_version(db, pruefteil)
    if version is None:
        raise RuntimeError(f"Keine aktive Katalogversion für {pruefteil}")

    assessment = readiness_repository.create_assessment(
        db,
        org_id=org_id,
        version_id=version.id,
        title="QA-Sample",
        created_by_user_id=user_id,
    )

    tree = checklist_repository.get_tree(db, version.id)
    neg_set = False
    for aspect in tree:
        cyc = cycle(_STATUS_CYCLE.get(aspect.bewertungstyp, _STATUS_CYCLE["ABCD"]))
        for item in getattr(aspect, "_items", []):
            status = next(cyc)
            # Erste rote/negative Antwort markiert negative Folgen → triggert Lückenliste.
            negative = False
            if not neg_set and status in ("C", "D", "nein"):
                negative = True
                neg_set = True
            readiness_repository.upsert_answer(
                db,
                org_id=org_id,
                assessment_id=assessment.id,
                item_id=item.id,
                status=status,
                note="QA-Sample-Antwort" if status == "erfuellt" else None,
                user_id=user_id,
                negative_folgen=negative,
            )
    return assessment.id
