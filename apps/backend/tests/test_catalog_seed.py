"""Tests für den Checklisten-Katalog-Seed.

Nutzt db_session aus conftest; seed wird direkt auf die In-Memory-DB angewendet.
"""

from __future__ import annotations

import pytest

from seed.seed_checklists import seed_from_files
from app.repositories.checklist_repository import (
    count_items,
    get_active_version,
    list_versions,
)


@pytest.fixture()
def seeded_db(db_session):
    """db_session mit einmaligem Seed."""
    seed_from_files(db_session)
    return db_session


def test_seed_idempotent(db_session):
    """Zweimaliger Seed darf keine Duplikate erzeugen."""
    seed_from_files(db_session)
    seed_from_files(db_session)

    versions = list_versions(db_session)
    # Genau 2 Versionen: je eine für 1a und 1b
    assert len(versions) == 2


def test_teil_1a_has_qb3(seeded_db):
    """Teil 1a muss QB3 enthalten."""
    cv = get_active_version(seeded_db, "1a")
    assert cv is not None

    from app.repositories.checklist_repository import get_tree
    aspects = get_tree(seeded_db, cv.id)
    qb_keys = {a.qb_key for a in aspects}
    assert "QB3" in qb_keys


def test_teil_1b_has_no_qb3(seeded_db):
    """Teil 1b darf KEINEN QB3 enthalten (kein QB3 laut Spec)."""
    cv = get_active_version(seeded_db, "1b")
    assert cv is not None

    from app.repositories.checklist_repository import get_tree
    aspects = get_tree(seeded_db, cv.id)
    qb_keys = {a.qb_key for a in aspects}
    assert "QB3" not in qb_keys


def test_item_count_1a(seeded_db):
    """Teil 1a muss >40 Items enthalten."""
    cv = get_active_version(seeded_db, "1a")
    assert cv is not None
    total = count_items(seeded_db, cv.id)
    assert total > 40


def test_item_count_1b(seeded_db):
    """Teil 1b muss >40 Items enthalten."""
    cv = get_active_version(seeded_db, "1b")
    assert cv is not None
    total = count_items(seeded_db, cv.id)
    assert total > 40


def test_is_active_exactly_one_per_pruefteil(seeded_db):
    """Genau eine aktive Version je Prüfteil."""
    for pruefteil in ("1a", "1b"):
        versions = list_versions(seeded_db, pruefteil=pruefteil)
        active = [v for v in versions if v.is_active]
        assert len(active) == 1, f"Prüfteil {pruefteil}: {len(active)} aktive Versionen erwartet genau 1"


def test_item_sort_order_positive(seeded_db):
    """sort_order aller Items muss > 0 sein."""
    from app.models.checklist import ChecklistItem
    items = seeded_db.query(ChecklistItem).all()
    assert len(items) > 0
    for item in items:
        assert item.sort_order > 0
