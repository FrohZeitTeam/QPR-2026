"""Portfolio-/Mehr-Standort-Übersicht (#100, Multi-Zugang).

Aggregiert über ALLE Orgs, in denen der eingeloggte Nutzer Mitglied ist
(Heim-Org + Standorte des Trägers + Berater-Mandanten). Pro Org ein
Readiness-Kurzstatus. Hart tenant-sicher: nur eigene Mitgliedschaften; jeder
Einzel-Score bleibt org-scoped.

Performance (#223 part 2): Pro Org wird primär die denormalisierte
``org_readiness_summary`` gelesen (1 SELECT je Org, kein Katalog-Tree-Build).
Fallback auf den teuren ``build_assessment_detail``-Pfad nur für Orgs OHNE
Summary-Eintrag (Legacy / vor Backfill / Edge-Cases).
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.db.session import get_db
from app.models.org_readiness_summary import OrgReadinessSummary
from app.repositories import membership_repository, readiness_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services import readiness_service

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class PortfolioItem(BaseModel):
    org_id: int
    name: str
    pruefteil: str | None
    role: str
    is_primary: bool
    is_standort: bool          # Standort eines Trägers (parent_org_id gesetzt)
    has_check: bool
    overall_ampel: str         # gruen | gelb | rot | grau | n/a
    overall_score: float | None
    bereiche_rot: int          # QBs mit Handlungsbedarf (Ampel rot)
    last_updated: datetime | None


class PortfolioResponse(BaseModel):
    orgs: list[PortfolioItem]
    anzahl: int


@router.get("", response_model=PortfolioResponse)
def get_portfolio(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    # org_id → (role, is_primary). Heim-Org auch ohne Membership-Zeile aufnehmen.
    managed: dict[int, tuple[str, bool]] = {}
    for m in membership_repository.list_for_user(db, ctx.user.id):
        managed[m.org_id] = (m.role, m.is_primary)
    if ctx.user.org_id not in managed:
        managed[ctx.user.org_id] = (ctx.user.role, True)

    items: list[PortfolioItem] = []
    for org_id, (role, is_primary) in managed.items():
        org = get_organization_by_id(db, org_id)
        if org is None or org.deleted_at is not None:
            continue

        ampel, score, rot, last, has_check = "n/a", None, 0, None, False

        # Hot path: denormalisierte Summary (1 SELECT, kein Tree-Build, #223 part 2).
        summary = db.get(OrgReadinessSummary, org.id)
        if summary is not None and summary.last_updated is not None:
            has_check = True
            ampel = summary.overall_ampel or "grau"
            score = summary.overall_score
            rot = summary.bereiche_rot or 0
            last = summary.last_updated
        else:
            # Fallback für nicht-migrierte Orgs (vor Backfill / Legacy).
            assessments = readiness_repository.list_assessments(db, org.id)
            if assessments:
                a = assessments[0]
                has_check = True
                last = a.updated_at
                detail = readiness_service.build_assessment_detail(db, org.id, a.id)
                if detail is not None:
                    sc = detail["scores"]
                    ampel = sc.get("overall_ampel", "grau")
                    score = sc.get("overall_score")
                    rot = sum(1 for v in sc.get("qb_scores", {}).values() if v.get("ampel") == "rot")

        items.append(PortfolioItem(
            org_id=org.id, name=org.name, pruefteil=org.pruefteil,
            role=role, is_primary=is_primary,
            is_standort=org.parent_org_id is not None,
            has_check=has_check, overall_ampel=ampel, overall_score=score,
            bereiche_rot=rot, last_updated=last,
        ))

    # Heim-Org/Träger zuerst, dann nach Name
    items.sort(key=lambda i: (not i.is_primary, i.name.lower()))
    return PortfolioResponse(orgs=items, anzahl=len(items))
