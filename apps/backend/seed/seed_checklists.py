"""Idempotenter Seed-Loader für die QPR-Checklisten-Kataloge.

Lädt beide YAML-Dateien (qpr_2026_teil_1a.yaml, qpr_2026_teil_1b.yaml) und
schreibt checklist_versions, checklist_aspects und checklist_items.

Idempotenz: existiert (pruefteil, version) bereits → wird übersprungen.
is_active-Flag: neueste Version je pruefteil aktiv, ältere deaktiviert.

Ausführen:
    python -m seed.seed_checklists
"""

from __future__ import annotations

import os
from datetime import date

import yaml
from sqlalchemy.orm import Session

from app.models.checklist import ChecklistAspect, ChecklistItem, ChecklistVersion

_DEFAULT_YAML_DIR = os.path.join(os.path.dirname(__file__), "checklists")
_DEFAULT_FILES = [
    os.path.join(_DEFAULT_YAML_DIR, "qpr_2026_teil_1a.yaml"),
    os.path.join(_DEFAULT_YAML_DIR, "qpr_2026_teil_1b.yaml"),
]


def seed_from_files(
    db: Session,
    paths: list[str] | None = None,
) -> None:
    """Seedet Katalog-Daten aus YAML-Dateien in die DB (idempotent).

    Args:
        db:    Offene SQLAlchemy-Session.
        paths: Liste von YAML-Pfaden. Default: beide Katalog-YAMLs.
    """
    if paths is None:
        paths = _DEFAULT_FILES

    for path in paths:
        _seed_file(db, path)

    # is_active: je pruefteil neueste Version (höchste id) aktiv setzen
    _update_active_flags(db)


def _seed_file(db: Session, path: str) -> None:
    """Verarbeitet eine einzelne YAML-Datei."""
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    pruefteil: str = data["pruefteil"]
    version: str = data["version"]
    valid_from_raw: str = data["valid_from"]
    valid_from: date = date.fromisoformat(valid_from_raw)

    # Idempotenz: existiert bereits → skip
    existing = (
        db.query(ChecklistVersion)
        .filter(
            ChecklistVersion.pruefteil == pruefteil,
            ChecklistVersion.version == version,
        )
        .one_or_none()
    )
    if existing is not None:
        return

    cv = ChecklistVersion(
        pruefteil=pruefteil,
        version=version,
        valid_from=valid_from,
        is_active=False,  # wird am Ende durch _update_active_flags gesetzt
    )
    db.add(cv)
    db.flush()  # id erzeugen

    aspect_sort = 0
    for qb_data in data.get("qbs", []):
        qb_key: str = qb_data["qb_key"]
        qb_title: str = qb_data["qb_title"]

        for aspect_data in qb_data.get("aspects", []):
            aspect_sort += 1
            aspect = ChecklistAspect(
                version_id=cv.id,
                qb_key=qb_key,
                qb_title=qb_title,
                aspect_code=aspect_data["aspect_code"],
                aspect_title=aspect_data["aspect_title"],
                sort_order=aspect_sort,
            )
            db.add(aspect)
            db.flush()

            item_sort = 0
            for item_data in aspect_data.get("items", []):
                item_sort += 1
                item = ChecklistItem(
                    aspect_id=aspect.id,
                    item_code=item_data["item_code"],
                    text=item_data["text"],
                    help_text=item_data.get("help_text"),
                    evidence_hint=item_data.get("evidence_hint"),
                    sort_order=item_sort,
                )
                db.add(item)

    db.commit()


def _update_active_flags(db: Session) -> None:
    """Setzt is_active=True für die neueste Version je pruefteil, alle anderen False."""
    for pruefteil in ("1a", "1b"):
        versions = (
            db.query(ChecklistVersion)
            .filter(ChecklistVersion.pruefteil == pruefteil)
            .order_by(ChecklistVersion.id.desc())
            .all()
        )
        for i, v in enumerate(versions):
            new_active = i == 0  # neueste (höchste id) = aktiv
            if v.is_active != new_active:
                v.is_active = new_active
    db.commit()


if __name__ == "__main__":
    # Standalone-Ausführung: eigene DB-Session erzeugen
    # Import hier, damit kein zirkulärer Import beim Modul-Import
    import app.models  # noqa: F401 — registriert alle Tables am Base.metadata

    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        seed_from_files(db)
        print("Katalog-Seed abgeschlossen.")
    finally:
        db.close()
