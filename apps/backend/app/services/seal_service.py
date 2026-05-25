"""QM-Prüfsiegel (#18) — „vorbereitet nach QPR 2026".

Leitplanken (bewusst, siehe Issue #18):
- KEINE Irreführung: das Siegel bestätigt die **Selbst-Vorbereitung mit QPR-2026**,
  ausdrücklich KEINE amtliche MD-Bewertung. Wording konservativ; finaler UWG-Check
  durch Menschen empfohlen.
- An Substanz gekoppelt: nur „gültig", wenn die Bestandsaufnahme abgeschlossen ist
  UND kein offener Handlungsbedarf besteht (Ampel nicht rot).
- Verifizierbar: der Code ist der öffentliche Assessment-Token; eine öffentliche
  Verify-Seite bestätigt Echtheit + Stand. Opt-in durch Teilen des Links (kein
  Verzeichnis, keine ungefragte Veröffentlichung).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.readiness import ReadinessAssessment
from app.repositories import readiness_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services.readiness_service import build_assessment_detail


def _payload(db: Session, assessment: ReadinessAssessment) -> dict[str, Any]:
    org = get_organization_by_id(db, assessment.org_id)
    detail = build_assessment_detail(db, assessment.org_id, assessment.id)
    overall = (detail or {}).get("scores", {}).get("overall_ampel", "n/a")

    completed = assessment.status == "completed" and assessment.completed_at is not None
    # Gültig nur bei abgeschlossener Bestandsaufnahme OHNE offenen Handlungsbedarf.
    eligible = completed and overall in ("gruen", "gelb")

    return {
        "eligible": eligible,
        "org_name": org.name if org else "",
        "pruefteil": getattr(org, "pruefteil", None) if org else None,
        "ampel": overall,
        "completed_at": assessment.completed_at,
        "stand": assessment.completed_at or assessment.updated_at,
        "code": assessment.public_token,
    }


def org_seal(db: Session, org_id: int) -> dict[str, Any] | None:
    """Siegel-Status zum neuesten Assessment der Org (für die App-Ansicht)."""
    items = readiness_repository.list_assessments(db, org_id)
    if not items:
        return None
    return _payload(db, items[0])


def verify(db: Session, token: str) -> dict[str, Any] | None:
    """Öffentliche Verifikation per Code (Assessment-Token), org-übergreifend."""
    assessment = (
        db.query(ReadinessAssessment)
        .filter(ReadinessAssessment.public_token == token)
        .first()
    )
    if assessment is None:
        return None
    return _payload(db, assessment)
