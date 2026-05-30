"""Issue #223 part 1 — Katalog-N+1 + staff_members-Lazy: Query-Count-Asserts.

Diese Tests prüfen *Performance-Eigenschaften* (Anzahl SQL-Statements), die
sich der Code nicht vom Verhalten her ansehen lässt — sie sind das einzige
Sicherheitsnetz dagegen, dass jemand das selectinload/Lazy-Setup versehentlich
wieder zurückdreht.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date

import pytest
from sqlalchemy import event

from app.models.checklist import ChecklistAspect, ChecklistItem, ChecklistVersion
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.repositories import checklist_repository
from app.repositories.organization_repository import (
    get_organization_by_id,
    get_organization_with_staff,
)


@contextmanager
def _count_queries(db_session):
    """Zählt SQL-SELECTs, die auf der gegebenen Session laufen."""
    bind = db_session.get_bind()
    counts = {"n": 0}

    def _before_cursor(conn, cursor, statement, parameters, context, executemany):
        # Nur SELECTs zählen — DML (INSERT/UPDATE) interessiert uns für die
        # Read-Performance des Katalogs/der Org-Ladung nicht.
        if statement.lstrip().upper().startswith("SELECT"):
            counts["n"] += 1

    event.listen(bind, "before_cursor_execute", _before_cursor)
    try:
        yield counts
    finally:
        event.remove(bind, "before_cursor_execute", _before_cursor)


def _seed_minimal_catalog(db_session, n_aspects: int = 5, items_per_aspect: int = 4) -> int:
    """Legt eine kleine Katalogversion an und liefert die version_id zurück."""
    cv = ChecklistVersion(
        pruefteil="1a", version="perf-test", valid_from=date(2026, 1, 1), is_active=False,
    )
    db_session.add(cv)
    db_session.flush()
    for ai in range(n_aspects):
        asp = ChecklistAspect(
            version_id=cv.id,
            qb_key="QB1",
            qb_title="QB1",
            aspect_code=f"QB1.{ai}",
            aspect_title=f"Aspekt {ai}",
            sort_order=ai,
        )
        db_session.add(asp)
        db_session.flush()
        for ii in range(items_per_aspect):
            db_session.add(ChecklistItem(
                aspect_id=asp.id,
                item_code=f"QB1.{ai}.{ii}",
                text=f"Item {ai}.{ii}",
                sort_order=ii,
            ))
    db_session.commit()
    return cv.id


# ── A) Katalog-N+1 ────────────────────────────────────────────────────────────


def test_get_tree_uses_selectinload_two_queries(db_session):
    """get_tree() feuert genau 2 SELECTs (aspects + items via selectinload)
    — keine N+1-Schleife über die Aspekte."""
    # Cache zwischen Tests leeren — die Repository-LRU lebt im Modul.
    checklist_repository._get_tree_cached.cache_clear()

    version_id = _seed_minimal_catalog(db_session, n_aspects=6, items_per_aspect=3)

    with _count_queries(db_session) as counts:
        tree = checklist_repository.get_tree(db_session, version_id)

    assert len(tree) == 6
    assert all(len(a._items) == 3 for a in tree)
    assert counts["n"] <= 2, (
        f"get_tree sollte mit selectinload genau 2 Queries machen, war: {counts['n']}"
    )


def test_get_tree_lru_cache_zero_queries_on_repeat(db_session):
    """Zweiter Aufruf mit identischer (db, version_id) → 0 Queries (Cache-Treffer)."""
    checklist_repository._get_tree_cached.cache_clear()

    version_id = _seed_minimal_catalog(db_session, n_aspects=4, items_per_aspect=2)

    # Erster Aufruf füllt den Cache (Query-Count uninteressant — siehe Test oben).
    first = checklist_repository.get_tree(db_session, version_id)
    assert first  # Sanity

    with _count_queries(db_session) as counts:
        second = checklist_repository.get_tree(db_session, version_id)

    # Identitätsgleich (lru_cache liefert dasselbe Listenobjekt zurück).
    assert second is first
    assert counts["n"] == 0, (
        f"Zweiter get_tree-Aufruf sollte 0 Queries machen (lru_cache), war: {counts['n']}"
    )


# ── B) staff_members lazy entfernen ───────────────────────────────────────────


def test_get_organization_by_id_default_does_not_load_staff(db_session):
    """Default Org-Load lädt staff_members NICHT eager.

    Wir prüfen das nicht über interne SQLAlchemy-State-APIs (zu spröde),
    sondern über das beobachtbare Verhalten: nach get_organization_by_id darf
    KEINE Query zusätzlich gefeuert worden sein, die staff_members lädt.
    Konkreter Asserts: ein zweiter Helper, der `getattr(org, 'staff_members', None)`
    erzwingt, MUSS eine zusätzliche Query auslösen (Lazy-Load).
    """
    org = Organization(name="Org A", pruefteil="1a")
    db_session.add(org)
    db_session.flush()
    db_session.add(StaffMember(
        org_id=org.id, first_name="A", last_name="B",
        functions=["leitung"], primary_qualification="PFK",
    ))
    db_session.commit()
    org_id = org.id
    db_session.expire_all()

    with _count_queries(db_session) as counts_load:
        org_loaded = get_organization_by_id(db_session, org_id)
        assert org_loaded is not None
    queries_for_load = counts_load["n"]

    with _count_queries(db_session) as counts_access:
        # Erst beim Zugriff darf der Lazy-Load passieren.
        _ = list(org_loaded.staff_members)
    queries_for_access = counts_access["n"]

    # Default-Load: höchstens 1 Query (die Org-Selektion).
    assert queries_for_load <= 1, (
        f"get_organization_by_id sollte nicht eager staff_members laden — "
        f"hat aber {queries_for_load} Queries gefeuert"
    )
    # Lazy-Zugriff muss eine eigene Query auslösen (sonst war es eager).
    assert queries_for_access >= 1, (
        "Zugriff auf .staff_members nach default-Load sollte einen Lazy-Load "
        "auslösen — tat es aber nicht (Hinweis auf wieder eingebautes selectin)."
    )


def test_get_organization_with_staff_loads_staff_eagerly(db_session):
    """get_organization_with_staff() lädt staff_members in EINEM Roundtrip mit."""
    org = Organization(name="Org B", pruefteil="1a")
    db_session.add(org)
    db_session.flush()
    db_session.add_all([
        StaffMember(
            org_id=org.id, first_name="X", last_name="Y",
            functions=["qmb"], primary_qualification="QMB",
        ),
        StaffMember(
            org_id=org.id, first_name="P", last_name="Q",
            functions=["leitung"], primary_qualification="PFK",
        ),
    ])
    db_session.commit()
    org_id = org.id
    db_session.expire_all()

    with _count_queries(db_session) as counts_load:
        org_loaded = get_organization_with_staff(db_session, org_id)
        # Zugriff jetzt darf NICHT zusätzlich queryen.
        members = list(org_loaded.staff_members)

    assert len(members) == 2
    # selectinload: Org-SELECT + Staff-IN-SELECT = 2 Queries — kein dritter
    # Roundtrip beim Zugriff.
    assert counts_load["n"] <= 2, (
        f"get_organization_with_staff sollte staff in <=2 Queries laden, "
        f"war: {counts_load['n']}"
    )
