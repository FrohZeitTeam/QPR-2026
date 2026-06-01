"""Inferenz-Service — gemeinsamer Hook für PUT /profil, Onboarding und Backfill.

Hintergrund (Issue: org_pflicht_status leer):
Vor diesem Service lief die N2-Inferenz NUR auf explizites POST
``/api/cockpit/atlas/inferenz-run``. In der Praxis hat das niemand getriggert
— Folge: ``org_pflicht_status`` war für ALLE Orgs leer und der Chat-USP
„Was gilt für mich?" lieferte konsequent Null-Ergebnisse.

Diese Funktion extrahiert die Logik aus
``app.api.cockpit_atlas.post_inferenz_run`` in eine wiederverwendbare
Service-Funktion. Sie wird gerufen:

* nach PUT /api/cockpit/atlas/profil   (siehe cockpit_atlas.put_profil)
* nach erfolgreichem Onboarding        (siehe api/org.onboard / onboard_google)
* aus dem Backfill-CLI                  (scripts/backfill_inferenz.py)

Der ``atlas_repo`` muss vom Caller injiziert werden — der Service hat
absichtlich keine Kenntnis von ``app.state``, damit er auch aus CLI-Scripts
ohne FastAPI-App nutzbar ist (siehe ``load_atlas_for_cli``).

Idempotenz: bulk_upsert respektiert bestehende User-Overrides (siehe
ADR 0004 Grundprinzip 2) — wiederholte Aufrufe sind sicher.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.atlas import AtlasFilter, InferenceEngine
from app.atlas.loader import AtlasRepository
from app.repositories import org_pflicht_status_repository as status_repo
from app.services.org_profil_builder import build_org_profil_from_db

logger = logging.getLogger(__name__)


def run_inference_for_org(
    db: Session,
    org_id: int,
    atlas_repo: AtlasRepository,
    *,
    user_id: int | None = None,
    grund: str = "Atlas-Inferenz (auto)",
    commit: bool = True,
) -> dict[str, int]:
    """Triggert die Inferenz-Engine für ``org_id`` und schreibt Status-Vorschläge.

    Args:
        db: SQLAlchemy-Session (offen, wird bei ``commit=True`` committet)
        org_id: Ziel-Organisation
        atlas_repo: Geladene AtlasRepository (aus app.state oder load_atlas_for_cli)
        user_id: Wer hat die Inferenz angestoßen (None = System/Onboarding/Backfill)
        grund: Audit-Grund für die History (siehe org_pflicht_status_history.grund)
        commit: Wenn False, übernimmt der Caller den Commit (z. B. in Tests).

    Returns:
        Dict mit count_evaluated, count_upserted, count_overrides_geschuetzt,
        count_klaerung_noetig — identisch zum InferenzRunResult-Schema des
        HTTP-Endpoints, damit der Hook leichtgewichtig austauschbar ist.
    """
    profil = build_org_profil_from_db(db, org_id)
    filt = AtlasFilter(atlas_repo)
    engine = InferenceEngine()

    relevante = filt.relevante_pflichten(profil)

    pre_status = {s.pflicht_id: s for s in status_repo.get_by_org(db, org_id)}

    items: list[dict] = []
    klaerung_noetig = 0
    count_evaluated = 0
    for fp in relevante:
        result = engine.evaluate(fp.pflicht, profil)
        if result is None:
            continue
        count_evaluated += 1
        status_value = result.status_vorschlag.value
        if status_value == "klaerung-noetig" or result.profil_unvollstaendig:
            klaerung_noetig += 1
        items.append({
            "pflicht_id": fp.pflicht.id,
            "status": status_value,
            "notiz": result.begruendung or None,
        })

    inferenz_ids = {it["pflicht_id"] for it in items}
    overrides_geschuetzt = sum(
        1
        for pid, s in pre_status.items()
        if pid in inferenz_ids and s.ueberschrieben_durch is not None
    )

    rows = status_repo.bulk_upsert(
        db,
        org_id=org_id,
        items=items,
        status_quelle="inferenz",
        geaendert_durch=user_id,
        grund=grund,
    )
    if commit:
        db.commit()

    count_upserted = len(rows) - overrides_geschuetzt
    return {
        "count_evaluated": count_evaluated,
        "count_upserted": count_upserted,
        "count_overrides_geschuetzt": overrides_geschuetzt,
        "count_klaerung_noetig": klaerung_noetig,
    }


def run_inference_safe(
    db: Session,
    org_id: int,
    atlas_repo: AtlasRepository | None,
    *,
    user_id: int | None = None,
    grund: str = "Atlas-Inferenz (auto)",
) -> dict[str, int] | None:
    """Best-effort-Wrapper für API-Hooks (PUT /profil, Onboarding).

    Schluckt jeden Fehler und gibt None zurück — die Inferenz darf weder den
    User-Flow blockieren noch eine Transaktion mit Profil-Updates kippen. Wir
    loggen warning-Level (nicht error), damit Sentry nicht spammt: wenn der
    Atlas beim Boot scheiterte, ist das schon error-loggt; ein zweiter
    error-Log pro Profil-PUT würde nur Rauschen erzeugen.

    Returns:
        Result-Dict bei Erfolg, None bei jeder Art von Fehler oder wenn
        ``atlas_repo`` None ist (Atlas nicht geladen).
    """
    if atlas_repo is None:
        logger.warning(
            "inferenz_hook_skipped — atlas_repo=None (org_id=%s)", org_id,
        )
        return None
    try:
        return run_inference_for_org(
            db, org_id, atlas_repo, user_id=user_id, grund=grund,
        )
    except Exception as exc:  # noqa: BLE001 — Hook darf nie eskalieren
        logger.warning(
            "inferenz_hook_failed org_id=%s err=%s", org_id, exc, exc_info=True,
        )
        try:
            db.rollback()
        except Exception:  # pragma: no cover
            pass
        return None


def load_atlas_for_cli() -> AtlasRepository | None:
    """Lädt den Atlas außerhalb der FastAPI-App (für scripts/backfill_*).

    Returns:
        Geladene Repository oder None wenn Schema/Path fehlt (CLI gibt dann
        einen sprechenden Exit-Code aus).
    """
    from app.atlas import load_atlas
    try:
        return load_atlas(strict=False)
    except Exception as exc:  # noqa: BLE001
        logger.error("atlas_load_for_cli_failed: %s", exc, exc_info=True)
        return None
