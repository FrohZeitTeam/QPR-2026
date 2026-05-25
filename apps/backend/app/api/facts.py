"""Fakten-API (P1) — prefix /api/org.

GET /api/org/facts  — read-only-Sicht der assemblierten Org-Wahrheit (gefiltert
über die strikte PII-Allowlist; optional ?prefix=).
PUT /api/org/facts/{fact_key}  — expliziter Nutzer-Override (source='manuell',
confidence='explizit'). 422 bei nicht-allowlistetem Key oder nicht-JSON-Wert.

Org-scoped über den Auth-Kontext; keine Cross-Org-Lecks.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_usable_org
from app.db.session import get_db
from app.schemas.facts import FactUpsertRequest, FactView, OrgFactsResponse
from app.services import facts_service

router = APIRouter(prefix="/api/org", tags=["facts"])


def _is_json_serializable(value: object) -> bool:
    try:
        json.dumps(value)
        return True
    except (TypeError, ValueError):
        return False


@router.get("/facts", response_model=OrgFactsResponse)
def get_org_facts(
    prefix: str | None = None,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Assemblierte, gefilterte Fakten-Sicht der Org (PII-Allowlist, §5.1)."""
    facts = facts_service.build_facts(db, ctx.org_id)

    out: list[FactView] = []
    for key in sorted(facts.values.keys()):
        if not facts_service.is_fact_allowed(key):
            continue
        if prefix and not key.startswith(prefix):
            continue
        prov = facts.provenance(key)
        out.append(
            FactView(
                fact_key=key,
                value=facts.values.get(key),
                source=prov.source if prov else "stammdaten",
                confidence=prov.confidence if prov else facts_service.EXPLIZIT,
                reason=prov.reason if prov else None,
                valid_at=prov.valid_at if prov else None,
            )
        )

    return OrgFactsResponse(org_id=ctx.org_id, facts=out)


@router.put("/facts/{fact_key}", response_model=FactView)
def put_org_fact(
    fact_key: str,
    payload: FactUpsertRequest,
    ctx: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    """Expliziter Nutzer-Override eines Fakts (§5.2). Explizit gewinnt gegen jeden
    abgeleiteten Wert. 422 bei nicht-allowlistetem Key oder nicht-JSON-Wert."""
    if not facts_service.is_fact_allowed(fact_key):
        raise HTTPException(
            status_code=422, detail=f"fact_key '{fact_key}' ist nicht erlaubt"
        )
    if not _is_json_serializable(payload.value):
        raise HTTPException(
            status_code=422, detail="value muss JSON-serialisierbar sein"
        )

    fact = facts_service.set_fact(
        db,
        ctx.org_id,
        fact_key,
        payload.value,
        source="manuell",
        confidence=facts_service.EXPLIZIT,
        reason=payload.reason,
    )
    return FactView(
        fact_key=fact.fact_key,
        value=fact.value_json,
        source=fact.source,
        confidence=fact.confidence,
        reason=fact.reason,
        valid_at=fact.valid_at,
    )
