"""Checklist-Repository — globale Katalog-Abfragen (nicht org-scoped)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.checklist import ChecklistAspect, ChecklistItem, ChecklistVersion


def get_active_version(db: Session, pruefteil: str) -> ChecklistVersion | None:
    """Gibt die aktive Katalogversion für den Prüfteil zurück.

    Robust gegen versehentlich mehrere aktive Versionen (z. B. paralleler Seed):
    statt .one_or_none() (würde 500 werfen) deterministisch die neueste
    (höchstes valid_from, dann höchste id) zurückgeben.
    """
    return (
        db.query(ChecklistVersion)
        .filter(
            ChecklistVersion.pruefteil == pruefteil,
            ChecklistVersion.is_active.is_(True),
        )
        .order_by(ChecklistVersion.valid_from.desc(), ChecklistVersion.id.desc())
        .first()
    )


def item_belongs_to_version(db: Session, item_id: int, version_id: int) -> bool:
    """Prüft, ob ein ChecklistItem zur angegebenen Katalogversion gehört."""
    return (
        db.query(ChecklistItem.id)
        .join(ChecklistAspect, ChecklistItem.aspect_id == ChecklistAspect.id)
        .filter(
            ChecklistItem.id == item_id,
            ChecklistAspect.version_id == version_id,
        )
        .first()
        is not None
    )


def list_versions(
    db: Session, pruefteil: str | None = None
) -> list[ChecklistVersion]:
    """Listet alle Katalogversionen, optional gefiltert nach Prüfteil."""
    q = db.query(ChecklistVersion)
    if pruefteil is not None:
        q = q.filter(ChecklistVersion.pruefteil == pruefteil)
    return q.order_by(ChecklistVersion.pruefteil, ChecklistVersion.id.desc()).all()


# Spezial-Aspekte, die je nach Org-Leistungsspektrum ausgeblendet werden (nur 1a).
_AKI_ASPECT = "QB3.2"     # außerklinische Intensivpflege
_PHKP_ASPECT = "QB3.3"    # psychiatrische häusliche Krankenpflege


def filter_tree_for_org(aspects: list[ChecklistAspect], org) -> list[ChecklistAspect]:
    """Blendet Spezial-Aspekte (AKI/pHKP) aus, wenn der Dienst sie nicht anbietet.

    Greift nur für Prüfteil 1a. Wird in Katalog-Anzeige UND Gaps/Scores genutzt,
    damit nicht angebotene Spezialfragen nicht fälschlich als Lücke erscheinen.
    """
    if getattr(org, "pruefteil", "1a") != "1a":
        return aspects
    out = []
    for a in aspects:
        code = getattr(a, "aspect_code", "")
        if code == _AKI_ASPECT and not getattr(org, "offers_aki", False):
            continue
        if code == _PHKP_ASPECT and not getattr(org, "offers_phkp", False):
            continue
        out.append(a)
    return out


def get_tree(db: Session, version_id: int) -> list[ChecklistAspect]:
    """Gibt alle Aspekte (sortiert) mit ihren Items für eine Version zurück.

    Lädt die Items-Liste via separater Query — vermeidet lazy-load-Probleme
    ohne Beziehungs-Setup in den Models.
    """
    aspects = (
        db.query(ChecklistAspect)
        .filter(ChecklistAspect.version_id == version_id)
        .order_by(ChecklistAspect.sort_order)
        .all()
    )
    # Items eager nachladen und als Attribut anhängen
    for aspect in aspects:
        aspect._items = (
            db.query(ChecklistItem)
            .filter(ChecklistItem.aspect_id == aspect.id)
            .order_by(ChecklistItem.sort_order)
            .all()
        )
    return aspects


def get_item(db: Session, item_id: int) -> ChecklistItem | None:
    """Lädt einen einzelnen ChecklistItem per PK."""
    return db.get(ChecklistItem, item_id)


def count_items(db: Session, version_id: int) -> int:
    """Zählt alle Items für eine Katalogversion."""
    return (
        db.query(ChecklistItem)
        .join(ChecklistAspect, ChecklistItem.aspect_id == ChecklistAspect.id)
        .filter(ChecklistAspect.version_id == version_id)
        .count()
    )
