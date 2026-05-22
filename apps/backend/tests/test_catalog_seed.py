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
    n1 = len(list_versions(db_session))
    seed_from_files(db_session)
    n2 = len(list_versions(db_session))

    # Vier Versionen: je 2026.1 + 2026.2 für 1a und 1b. Zweiter Seed fügt nichts hinzu.
    assert n1 == 4
    assert n2 == n1


def test_teil_1a_has_qb3(seeded_db):
    """Teil 1a muss QB3 enthalten."""
    cv = get_active_version(seeded_db, "1a")
    assert cv is not None

    from app.repositories.checklist_repository import get_tree
    aspects = get_tree(seeded_db, cv.id)
    qb_keys = {a.qb_key for a in aspects}
    assert "QB3" in qb_keys


def test_teil_1b_structure_qb1_qb2_qb3(seeded_db):
    """Feinschliff: Teil 1b hat QB1, QB2 UND QB3 (QB3 = einrichtungsbezogen QM/Hygiene),
    NICHT die alte (falsche) Struktur ohne QB3."""
    cv = get_active_version(seeded_db, "1b")
    assert cv is not None and cv.version == "2026.2"

    from app.repositories.checklist_repository import get_tree
    aspects = get_tree(seeded_db, cv.id)
    qb_keys = {a.qb_key for a in aspects}
    assert qb_keys == {"QB1", "QB2", "QB3"}
    # QB4/QB5 gibt es im echten 1b NICHT
    assert "QB4" not in qb_keys and "QB5" not in qb_keys


def test_teil_1a_structure_qb1_to_qb5(seeded_db):
    """Feinschliff: Teil 1a hat QB1–QB5."""
    cv = get_active_version(seeded_db, "1a")
    assert cv is not None and cv.version == "2026.2"
    from app.repositories.checklist_repository import get_tree
    qb_keys = {a.qb_key for a in get_tree(seeded_db, cv.id)}
    assert qb_keys == {"QB1", "QB2", "QB3", "QB4", "QB5"}


def test_bewertungstyp_derived(seeded_db):
    """bewertungstyp wird je QB/Prüfteil korrekt abgeleitet."""
    from app.repositories.checklist_repository import get_tree
    cv1a = get_active_version(seeded_db, "1a")
    by_qb_1a = {a.qb_key: a.bewertungstyp for a in get_tree(seeded_db, cv1a.id)}
    assert by_qb_1a["QB1"] == "ABCD"
    assert by_qb_1a["QB4"] == "freitext"
    assert by_qb_1a["QB5"] == "binaer"
    cv1b = get_active_version(seeded_db, "1b")
    by_qb_1b = {a.qb_key: a.bewertungstyp for a in get_tree(seeded_db, cv1b.id)}
    assert by_qb_1b["QB1"] == "ABCD"
    assert by_qb_1b["QB2"] == "freitext"
    assert by_qb_1b["QB3"] == "binaer"


def test_item_count_1a(seeded_db):
    """Teil 1a (neue Struktur) enthält substanziell viele Leitfragen-Items."""
    cv = get_active_version(seeded_db, "1a")
    assert cv is not None
    assert count_items(seeded_db, cv.id) >= 60


def test_item_count_1b(seeded_db):
    """Teil 1b (schlanke neue Struktur) enthält die Leitfragen-Items der 9 Aspekte."""
    cv = get_active_version(seeded_db, "1b")
    assert cv is not None
    assert count_items(seeded_db, cv.id) >= 20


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
