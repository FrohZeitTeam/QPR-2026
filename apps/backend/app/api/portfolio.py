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
from app.models.organization import Organization
from app.models.readiness import ReadinessAssessment
from app.repositories import membership_repository, readiness_repository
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

    if not managed:
        return PortfolioResponse(orgs=[], anzahl=0)

    # Bulk-Load (Issue #108, Multi-Zugang-Restposten): statt N×db.get(...)
    # in der Schleife alle Orgs + Summaries + letzte Assessments in genau
    # drei SELECTs holen. Die Schleife enricht dann ohne weitere DB-Calls,
    # solange die Summary-Zeile existiert (Hot-Path) — nur der Legacy-
    # Fallback ruft pro fehlender Summary noch build_assessment_detail.
    org_ids = list(managed.keys())
    orgs_by_id: dict[int, Organization] = {
        o.id: o
        for o in db.query(Organization)
        .filter(Organization.id.in_(org_ids))
        .filter(Organization.deleted_at.is_(None))
        .all()
    }
    summaries_by_id: dict[int, OrgReadinessSummary] = {
        s.org_id: s
        for s in db.query(OrgReadinessSummary)
        .filter(OrgReadinessSummary.org_id.in_(org_ids))
        .all()
    }
    # Nur für Orgs ohne Summary (= Fallback-Pfad) die Assessments bulk-laden.
    fallback_ids = [
        oid for oid in org_ids
        if oid in orgs_by_id and (
            summaries_by_id.get(oid) is None
            or summaries_by_id[oid].last_updated is None
        )
    ]
    latest_assessment_by_org: dict[int, ReadinessAssessment] = {}
    if fallback_ids:
        # Pro Org das jüngste Assessment in EINER Query (created_at DESC,
        # Python-side dedupliziert — billiger als ein Window-Function-SQL).
        rows = (
            db.query(ReadinessAssessment)
            .filter(ReadinessAssessment.org_id.in_(fallback_ids))
            .order_by(
                ReadinessAssessment.org_id,
                ReadinessAssessment.created_at.desc(),
            )
            .all()
        )
        for a in rows:
            latest_assessment_by_org.setdefault(a.org_id, a)

    items: list[PortfolioItem] = []
    for org_id, (role, is_primary) in managed.items():
        org = orgs_by_id.get(org_id)
        if org is None:
            continue

        ampel, score, rot, last, has_check = "n/a", None, 0, None, False

        # Hot path: denormalisierte Summary (kein zusätzlicher DB-Call —
        # alles oben gebulkt, #223 part 2 + #108).
        summary = summaries_by_id.get(org.id)
        if summary is not None and summary.last_updated is not None:
            has_check = True
            ampel = summary.overall_ampel or "grau"
            score = summary.overall_score
            rot = summary.bereiche_rot or 0
            last = summary.last_updated
        else:
            # Fallback für nicht-migrierte Orgs (vor Backfill / Legacy).
            a = latest_assessment_by_org.get(org.id)
            if a is not None:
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
