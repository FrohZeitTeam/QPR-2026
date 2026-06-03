"""Atlas-Admin-API — R&D-Operatoren-Endpoints (ADR 0005).

Endpoints (alle hinter ``require_admin`` — R&D-Whitelist via is_admin-Flag):
* ``GET    /api/admin/atlas/reife-stats``                      — Verteilung der Reifegrade.
* ``GET    /api/admin/atlas/pflichten``                        — ALLE Master-Pflichten inkl. entwurf.
* ``PUT    /api/admin/atlas/reife/{pflicht_id}``               — Reife per Override setzen (mit Audit).
* ``DELETE /api/admin/atlas/reife/{pflicht_id}/override``      — Override loeschen (zurueck auf YAML-Wert).

Sinn
----
Das Live-Cockpit filtert ``atlas_reife == 'entwurf'`` aus, weil diese
Pflichten juristisch ungepruefte KI-Recherche sind. Das R&D-Dashboard MUSS
diese Pflichten trotzdem sehen — Reviewer/Juristen brauchen den vollen
Pool, um Stueck fuer Stueck auf ``review`` und ``freigegeben`` zu heben.

``atlas_reife`` selbst lebt im YAML — wir koennen es nicht live aendern,
ohne das qm-research-Repo zu mutieren. Deshalb die Override-Tabelle
(``atlas_reife_override``, Migration 0056): der Loader rechnet die
"effektive Reife" als ``override IF EXISTS ELSE yaml`` und der API-Layer
hier biegt die Stats / Listen entsprechend um.

Tenant-Isolation
----------------
Reife-Stats sind org-unabhaengig (Plattform-Wissen). Die Rollen-Schranke
``require_admin`` ist der einzige Schutzmechanismus.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.atlas.loader import _reife_of
from app.core.auth import CurrentContext, require_admin
from app.db.session import get_db
from app.models.atlas_reife_audit import AtlasReifeAudit
from app.models.atlas_reife_override import REIFE_OVERRIDE_VALUES
from app.repositories import (
    atlas_reife_override_repository as override_repo,
    audit_repository,
)

router = APIRouter(prefix="/api/admin/atlas", tags=["admin-atlas"])


class ReifeStatsResponse(BaseModel):
    """Verteilung der atlas_reife-Werte ueber alle Master-Pflichten."""

    entwurf: int = Field(..., description="KI-recherchiert, juristisch UNGEPRUEFT — im Live-Cockpit ausgeblendet.")
    review: int = Field(..., description="In juristischer Pruefung — im Cockpit nur mit Disclaimer.")
    freigegeben: int = Field(..., description="Juristisch freigegeben — regulaer im Cockpit.")
    ueberarbeitung: int = Field(0, description="Re-Verifikation fand einen Fehler — muss korrigiert werden, nicht live.")
    gesamt: int = Field(..., description="Summe der Master-Pflichten (ohne Aliase).")
    live_sichtbar: int = Field(..., description="Anzahl der im Live-Cockpit angezeigten Pflichten (review+freigegeben).")


class AdminPflichtRow(BaseModel):
    """Eintrag fuer die R&D-Pflicht-Liste — wenig Felder, viel Reife."""

    id: str
    titel: str
    kategorie: str
    atlas_reife: str
    tier: str | None = None


def _get_atlas_repo(request: Request):
    repo = getattr(request.app.state, "atlas_repo", None)
    if repo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )
    return repo


@router.get("/reife-stats", response_model=ReifeStatsResponse)
def get_reife_stats(
    request: Request,
    _ctx: CurrentContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReifeStatsResponse:
    """Liefert die Verteilung der Reifegrade — fuer das R&D-Dashboard.

    Beispiel: ``{"entwurf": 191, "review": 30, "freigegeben": 0, "gesamt": 221,
    "live_sichtbar": 30}``. Wenn ``live_sichtbar`` klein ist, ist das Cockpit
    duenn besetzt und Reviewer muessen Entwuerfe hochziehen.

    Beruecksichtigt Overrides aus ``atlas_reife_override``: eine Pflicht,
    die per Admin-Toggle auf ``freigegeben`` gehoben wurde, zaehlt auch
    hier als ``freigegeben`` (nicht mehr als ``entwurf``)."""
    repo = _get_atlas_repo(request)
    override_map = override_repo.all_as_map(db)
    out = {"entwurf": 0, "review": 0, "freigegeben": 0, "ueberarbeitung": 0}
    masters = repo.get_all_including_entwurf()
    for p in masters:
        eff = repo.get_effective_reife(p.id, override_map=override_map)
        if eff in out:
            out[eff] += 1
    gesamt = len(masters)
    return ReifeStatsResponse(
        entwurf=out["entwurf"],
        review=out["review"],
        freigegeben=out["freigegeben"],
        ueberarbeitung=out["ueberarbeitung"],
        gesamt=gesamt,
        live_sichtbar=out["review"] + out["freigegeben"],
    )


@router.get("/pflichten", response_model=list[AdminPflichtRow])
def list_pflichten_including_entwurf(
    request: Request,
    _ctx: CurrentContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminPflichtRow]:
    """ALLE Master-Pflichten inkl. ``atlas_reife=entwurf`` — fuer R&D-Tabelle.

    Sortiert nach (reife, kategorie, id), damit Entwuerfe geblockt oben
    auftauchen und Reviewer den naechsten Kandidaten sofort sehen.

    Der angezeigte ``atlas_reife`` ist die effektive Reife (Override IF
    EXISTS ELSE YAML), damit Admin-Aenderungen sofort in der Liste sichtbar
    sind und der Reife-Filter im UI weiterhin korrekt arbeitet."""
    repo = _get_atlas_repo(request)
    override_map = override_repo.all_as_map(db)
    rows = [
        AdminPflichtRow(
            id=p.id,
            titel=p.titel,
            kategorie=p.kategorie,
            atlas_reife=repo.get_effective_reife(p.id, override_map=override_map),
            tier=repo.get_tier(p.id),
        )
        for p in repo.get_all_including_entwurf()
    ]
    # Reihenfolge: entwurf < review < freigegeben — Reviewer sehen offene
    # Punkte oben.
    reife_order = {"entwurf": 0, "review": 1, "freigegeben": 2}
    rows.sort(key=lambda r: (reife_order.get(r.atlas_reife, 99), r.kategorie, r.id))
    return rows


# ─── Reife-Override (PUT/DELETE) ──────────────────────────────────────────────

class SetReifeRequest(BaseModel):
    """Body fuer ``PUT /api/admin/atlas/reife/{pflicht_id}``."""

    neue_reife: str = Field(
        ...,
        description="Ziel-Reifegrad: 'entwurf' | 'review' | 'freigegeben'.",
    )
    grund: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="Begruendung fuer den Audit-Trail (Pflicht).",
    )


class ReifeOverrideResponse(BaseModel):
    """Response-Schema fuer Override-Endpoints."""

    pflicht_id: str
    effektive_reife: str = Field(
        ...,
        description="Nach der Operation effektiv geltende Reife.",
    )
    override_aktiv: bool = Field(
        ...,
        description="True wenn ein Override-Eintrag (noch) existiert.",
    )
    yaml_reife: str = Field(
        ...,
        description="Reife aus dem Pflicht-YAML (zur Anzeige im UI).",
    )


def _pflicht_or_404(repo, pflicht_id: str):
    p = repo.get(pflicht_id)
    if p is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pflicht {pflicht_id!r} ist im Atlas nicht bekannt",
        )
    return p


@router.put("/reife/{pflicht_id}", response_model=ReifeOverrideResponse)
def set_reife_override(
    pflicht_id: str,
    body: SetReifeRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReifeOverrideResponse:
    """Setzt einen Reife-Override fuer die Pflicht (mit Audit-Eintrag).

    Falls bereits ein Override existiert, wird er aktualisiert (kein 409 —
    das ist der pragmatische Reviewer-Flow: "Hop von review hoch auf
    freigegeben"). Der vorherige Wert geht als ``alt_reife`` in den
    Audit-Trail."""
    if body.neue_reife not in REIFE_OVERRIDE_VALUES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"neue_reife muss in {list(REIFE_OVERRIDE_VALUES)} liegen, "
                f"war: {body.neue_reife!r}"
            ),
        )
    repo = _get_atlas_repo(request)
    pflicht = _pflicht_or_404(repo, pflicht_id)
    yaml_reife = _reife_of(pflicht)

    entry, alt_override = override_repo.upsert(
        db,
        pflicht_id=pflicht_id,
        override_reife=body.neue_reife,
        user_id=ctx.user.id,
        grund=body.grund,
    )

    # alt_reife fuer den Audit-Trail: vorheriger Override ODER (wenn keiner
    # existierte) der YAML-Wert. So sieht man immer "was war effektiv vorher".
    alt_effektiv = alt_override if alt_override is not None else yaml_reife

    audit_repository.append(
        db,
        user_id=ctx.user.id,
        org_id=ctx.user.org_id,
        action="atlas.reife_override.set",
        entity_type="atlas_pflicht",
        entity_id=None,  # pflicht_id ist ein String — geht in payload statt entity_id
        payload={
            "pflicht_id": pflicht_id,
            "alt_reife": alt_effektiv,
            "neu_reife": body.neue_reife,
            "yaml_reife": yaml_reife,
            "grund": body.grund,
            "vorheriger_override": alt_override,
        },
    )

    # Dedizierte Reife-Audit-Zeile (typisierter History-Pfad). Liegt parallel
    # zum generischen audit_logs-Eintrag — die typisierte Tabelle erlaubt
    # spaeter pflicht-spezifische History-UIs ohne JSON-Parsing.
    audit_row = AtlasReifeAudit(
        pflicht_id=pflicht_id,
        alt_reife=alt_effektiv,
        neu_reife=body.neue_reife,
        geaendert_durch=ctx.user.id,
        grund=body.grund,
        atlas_version_sha=getattr(repo, "version", None),
    )
    db.add(audit_row)
    db.commit()

    return ReifeOverrideResponse(
        pflicht_id=pflicht_id,
        effektive_reife=entry.override_reife,
        override_aktiv=True,
        yaml_reife=yaml_reife,
    )


@router.delete(
    "/reife/{pflicht_id}/override",
    response_model=ReifeOverrideResponse,
)
def delete_reife_override(
    pflicht_id: str,
    request: Request,
    ctx: CurrentContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReifeOverrideResponse:
    """Loescht den Override — Pflicht faellt auf den YAML-Wert zurueck.

    Idempotent: wenn kein Override existiert, geben wir trotzdem 200 mit
    ``override_aktiv=False`` zurueck, damit das UI nicht zwischen "war
    schon weg" und "habe ich gerade geloescht" unterscheiden muss."""
    repo = _get_atlas_repo(request)
    pflicht = _pflicht_or_404(repo, pflicht_id)
    yaml_reife = _reife_of(pflicht)

    snapshot = override_repo.delete(db, pflicht_id=pflicht_id)
    if snapshot is not None:
        audit_repository.append(
            db,
            user_id=ctx.user.id,
            org_id=ctx.user.org_id,
            action="atlas.reife_override.delete",
            entity_type="atlas_pflicht",
            entity_id=None,
            payload={
                "pflicht_id": pflicht_id,
                "alt_reife": snapshot.override_reife,
                "neu_reife": yaml_reife,
                "yaml_reife": yaml_reife,
                "geloeschter_override_id": snapshot.id,
            },
        )
        # Dedizierte Reife-Audit-Zeile fuer die Pflicht-History.
        audit_row = AtlasReifeAudit(
            pflicht_id=pflicht_id,
            alt_reife=snapshot.override_reife,
            neu_reife=yaml_reife,
            geaendert_durch=ctx.user.id,
            grund="Override geloescht — Rueckfall auf YAML-Wert",
            atlas_version_sha=getattr(repo, "version", None),
        )
        db.add(audit_row)
        db.commit()

    return ReifeOverrideResponse(
        pflicht_id=pflicht_id,
        effektive_reife=yaml_reife,
        override_aktiv=False,
        yaml_reife=yaml_reife,
    )
