"""Öffentliche Atlas-Endpunkte (Issue #277).

Diese Endpunkte sind bewusst KEIN Auth-geschützt — Marketing-Seiten greifen
hier zu, um den "Konversations-Killer-Kit" (15 Top-Imposter-Pflichten aus dem
Atlas-Inventar) zu rendern.

Sicherheit:
- Keine Org-/User-Daten werden zurückgegeben, nur die öffentlich aus dem
  Atlas-YAML abgeleiteten Pflicht-Metadaten (Titel, Kategorie, Quelle,
  Sanktions-Hinweis, Übersehen-Hinweis).
- 503 wenn der Atlas (noch) nicht geladen ist — kein Silent-Fallback.
"""
from __future__ import annotations

from typing import Any

import yaml
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field


router = APIRouter(prefix="/api/atlas", tags=["atlas-public"])


# ─── Schemas ──────────────────────────────────────────────────────────────────

class KillerKitItem(BaseModel):
    """Eintrag im Konversations-Killer-Kit (1-Pager)."""
    id: str
    titel: str
    kategorie: str
    quelle_knapp: str
    sanktion: str = Field(
        description="Knapper Sanktions-Hinweis (z.B. 'Bußgeld bis 30.000 €' oder 'Sanktionsrisiko: hoch')."
    )
    hinweis: str = Field(
        description="Warum übersieht ein Pflegedienst diese Pflicht typischerweise?"
    )
    tier: str | None = None


class GlossarItem(BaseModel):
    """Eintrag im Atlas-Glossar (Issue #69) — Tooltip-Quelle fuer Fachbegriffe."""
    term: str = Field(description="Fachbegriff/Akronym (z.B. 'KRINKO', 'SGB XI').")
    definition: str = Field(
        description="Kurze Definition (max. ~240 Zeichen), gespeist aus dem Atlas."
    )
    source_pflicht_id: str | None = Field(
        default=None,
        description="ID der Pflicht im Atlas, aus der die Definition stammt.",
    )


# ─── Cache (lazy, beim ersten Aufruf) ─────────────────────────────────────────

# Modul-Level-Cache mit GENAU EINEM Eintrag. Key = id(atlas_repo) — wenn das
# Repo wechselt (Tests, Boot-Cycle), wird der alte Eintrag verworfen statt
# zusaetzlich gespeichert. Das verhindert einen langsamen Memory-Leak ueber
# wiederholte Test-Setups oder Atlas-Reloads in derselben Worker-Lifetime.
_CACHE: dict[str, Any] = {"repo_id": None, "items": None}

# Glossar-Cache: gleiches Schema wie _CACHE, separat damit Killer-Kit und
# Glossar sich nicht gegenseitig invalidieren.
_GLOSSAR_CACHE: dict[str, Any] = {"repo_id": None, "items": None}


# ─── Sortier-Hilfen ───────────────────────────────────────────────────────────

_SANKTIONSRISIKO_RANK = {"hoch": 3, "mittel": 2, "niedrig": 1, "keine": 0}
_TIER_RANK = {"A": 3, "B": 2, "C": 1}


def _entry_geldbusse(entry: dict[str, Any], pflicht_details: dict[str, Any]) -> int:
    """Holt die maximale geldbusse_bis_eur aus der detaillierten Pflicht-YAML
    (falls vorhanden, Master oder per alias_of). 0 wenn unbekannt."""
    pid = entry.get("id_vorschlag")
    if not pid:
        return 0
    detail = pflicht_details.get(pid)
    if detail is None:
        # Alias auf Master umlenken
        alias = entry.get("alias_of")
        if alias:
            detail = pflicht_details.get(alias)
    if detail is None:
        return 0
    sanktion = detail.get("sanktion") or {}
    val = sanktion.get("geldbusse_bis_eur")
    if isinstance(val, int):
        return val
    return 0


def _sanktion_hinweis(entry: dict[str, Any], geldbusse: int) -> str:
    """Baut den knappen Sanktions-Hinweis für die Karte.

    Bevorzugt konkrete Bußgeld-Summe, fällt auf Risikostufe zurück.
    """
    if geldbusse > 0:
        return f"Bußgeld bis {geldbusse:,} €".replace(",", ".")
    risiko = (entry.get("sanktionsrisiko") or "").strip()
    if risiko:
        return f"Sanktionsrisiko: {risiko}"
    return "Sanktionsrisiko nicht klassifiziert"


def _load_pflicht_details(atlas_path) -> dict[str, dict[str, Any]]:
    """Lädt für jede Pflicht-YAML das (id → rohes dict) — wir brauchen nur das
    sanktion-Feld zur Anreicherung. Bewusst leichtgewichtig (keine Pydantic-
    Validierung), denn fehlerhafte YAMLs werden vom load_atlas bereits gefangen.
    """
    out: dict[str, dict[str, Any]] = {}
    pflichten_dir = atlas_path / "pflichten"
    if not pflichten_dir.exists():
        return out
    for f in pflichten_dir.glob("**/*.yaml"):
        if f.name.startswith("_"):
            continue
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict) and isinstance(data.get("id"), str):
            out[data["id"]] = data
    return out


def _build_killer_kit(atlas_repo) -> list[KillerKitItem]:
    """Baut die Top-15-Liste aus scope/inventar.yaml.

    Filter: uebersehen_risiko == True.
    Sort:   geldbusse_bis_eur DESC -> sanktionsrisiko DESC -> tier ASC (A>B>C).
    Limit:  15.
    """
    inventar_path = atlas_repo.atlas_path / "scope" / "inventar.yaml"
    if not inventar_path.exists():
        return []
    try:
        inventar = yaml.safe_load(inventar_path.read_text(encoding="utf-8")) or []
    except Exception:
        return []
    if not isinstance(inventar, list):
        return []

    pflicht_details = _load_pflicht_details(atlas_repo.atlas_path)

    candidates: list[tuple[int, int, int, dict[str, Any]]] = []
    for entry in inventar:
        if not isinstance(entry, dict):
            continue
        if entry.get("uebersehen_risiko") is not True:
            continue
        geldbusse = _entry_geldbusse(entry, pflicht_details)
        risiko_rank = _SANKTIONSRISIKO_RANK.get(
            (entry.get("sanktionsrisiko") or "").strip(), 0
        )
        tier_rank = _TIER_RANK.get(entry.get("tier"), 0)
        # Sortierschlüssel: höhere Werte zuerst → wir negieren beim Sort
        candidates.append((geldbusse, risiko_rank, tier_rank, entry))

    candidates.sort(key=lambda t: (-t[0], -t[1], -t[2]))

    top = candidates[:15]

    items: list[KillerKitItem] = []
    for geldbusse, _risiko, _tier, entry in top:
        pid = entry.get("id_vorschlag") or "unknown"
        titel = entry.get("titel_skizze") or entry.get("titel") or pid
        kategorie = (entry.get("kategorie") or "").strip() or "sonstiges"
        quelle = (entry.get("quelle_knapp") or "").strip() or "siehe Atlas"
        hinweis = (entry.get("hinweis") or "").strip() or (
            "Wird in der Praxis oft übersehen — Atlas-Eintrag prüfen."
        )
        sanktion = _sanktion_hinweis(entry, geldbusse)
        tier = entry.get("tier") if entry.get("tier") in ("A", "B", "C") else None

        items.append(
            KillerKitItem(
                id=pid,
                titel=titel,
                kategorie=kategorie,
                quelle_knapp=quelle,
                sanktion=sanktion,
                hinweis=hinweis,
                tier=tier,
            )
        )
    return items


# ─── Endpunkt ─────────────────────────────────────────────────────────────────

@router.get("/killer-kit", response_model=list[KillerKitItem])
def get_killer_kit(request: Request) -> list[KillerKitItem]:
    """Liefert die 15 Top-Imposter-Pflichten aus dem Atlas-Inventar.

    Konversations-Killer-Kit (Issue #277): Pflichten mit
    `uebersehen_risiko: true`, sortiert nach Bußgeld-Höhe und Risikostufe.

    Cache-Strategie: In-Memory pro AtlasRepository — wird nur beim Atlas-Boot
    (oder Reload in Tests) neu berechnet.

    Returns:
        503 — wenn der Atlas nicht geladen ist (z.B. Submodule fehlt).
    """
    atlas_repo = getattr(request.app.state, "atlas_repo", None)
    if atlas_repo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )

    cache_key = id(atlas_repo)
    if _CACHE.get("repo_id") != cache_key:
        # Repo hat gewechselt (oder Cache ist leer / wurde geclearted) —
        # neu berechnen und den alten Eintrag ueberschreiben statt anhaengen.
        _CACHE["items"] = _build_killer_kit(atlas_repo)
        _CACHE["repo_id"] = cache_key
    return _CACHE["items"]


@router.get("/glossar", response_model=list[GlossarItem])
def get_glossar(request: Request) -> list[GlossarItem]:
    """Liefert das Atlas-Glossar (Issue #69) — Top-50 Pflicht-Fachbegriffe.

    Quelle ist der geladene AtlasRepository (Pflicht-Titel + recherche_notiz
    + quelle.gesetz/paragraph). Cockpit-UI nutzt die Liste, um Begriffe per
    dotted-underline + Tooltip im Text zu hinterlegen.

    Cache-Strategie: In-Memory pro AtlasRepository — wird nur bei Atlas-Reload
    neu berechnet.

    Returns:
        503 — wenn der Atlas nicht geladen ist (z.B. Submodule fehlt).
    """
    atlas_repo = getattr(request.app.state, "atlas_repo", None)
    if atlas_repo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )

    from app.services.atlas_glossar import extract_terms

    cache_key = id(atlas_repo)
    if _GLOSSAR_CACHE.get("repo_id") != cache_key:
        raw_items = extract_terms(atlas_repo, limit=50)
        _GLOSSAR_CACHE["items"] = [GlossarItem(**i) for i in raw_items]
        _GLOSSAR_CACHE["repo_id"] = cache_key
    return _GLOSSAR_CACHE["items"]
