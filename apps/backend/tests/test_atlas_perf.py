"""Atlas-Performance-Tests — Issue #223 (Welle 5).

Diese Tests sichern zwei Performance-Eigenschaften der
Atlas-Cockpit-Lade-Pfade ab, die der Code allein vom Verhalten her nicht
sichtbar macht:

A) ``selectinload`` für ``OrgPflichtStatus.user_override`` vermeidet N+1
   beim List-Pfad: Ein zusätzlicher Sammel-SELECT auf ``users``, statt
   N Einzel-SELECTs pro Status-Zeile mit Override.
B) Composite-Indexe ``ix_org_pflicht_status_org_pflicht`` und
   ``ix_org_pflicht_status_org_quelle`` halten ``get_by_org`` / ``get``
   bei 200 Pflichten unter 100 ms Wand-Zeit (auch auf SQLite-in-memory,
   wo wir trotzdem die Index-Existenz und die Plan-Wahl via ``EXPLAIN
   QUERY PLAN`` mitprüfen).

Hinweis: Die 100 ms-Schwelle ist auf SQLite-in-memory ein extrem laxer
SLO — auf Postgres deutlich schneller. Sie ist Regressions-Hard-Limit,
keine Mikro-Benchmark-Optimierung.
"""
from __future__ import annotations

import time
from contextlib import contextmanager

from sqlalchemy import event, inspect, text

from app.models.org_pflicht_status import OrgPflichtStatus
from app.models.organization import Organization
from app.models.user import User
from app.repositories import org_pflicht_status_repository as status_repo


# ── Hilfen ────────────────────────────────────────────────────────────────────


@contextmanager
def _count_queries(db_session):
    """Zählt SELECTs auf der Session — analog test_checklist_perf."""
    bind = db_session.get_bind()
    counts = {"n": 0, "statements": []}

    def _before_cursor(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            counts["n"] += 1
            counts["statements"].append(statement)

    event.listen(bind, "before_cursor_execute", _before_cursor)
    try:
        yield counts
    finally:
        event.remove(bind, "before_cursor_execute", _before_cursor)


def _seed_org_with_status(db_session, n_pflichten: int = 200) -> tuple[int, int]:
    """Legt eine Org + einen User + N Status-Zeilen an.

    Hälfte der Zeilen bekommt ``ueberschrieben_durch=user.id`` gesetzt —
    so kann der selectinload-Pfad sinnvoll geprüft werden.
    """
    org = Organization(name="Perf Org", pruefteil="1a")
    db_session.add(org)
    db_session.flush()

    user = User(
        org_id=org.id,
        email="perf@example.com",
        first_name="P",
        last_name="Q",
        role="inhaber",
        auth_provider="password",
        password_hash="x",
    )
    db_session.add(user)
    db_session.flush()

    for i in range(n_pflichten):
        row = OrgPflichtStatus(
            org_id=org.id,
            pflicht_id=f"pf.{i:04d}",
            status="erfuellt" if i % 2 == 0 else "klaerung-noetig",
            status_quelle="inferenz" if i % 3 != 0 else "manuell",
            ueberschrieben_durch=user.id if i % 2 == 0 else None,
        )
        db_session.add(row)
    db_session.commit()
    return org.id, user.id


# ── A) selectinload(OrgPflichtStatus.user_override) ──────────────────────────


def test_get_by_org_default_no_user_join(db_session):
    """Default-Verhalten unverändert: KEIN Join/zusätzlicher SELECT auf users.

    Wir prüfen das, indem wir nach dem Repository-Aufruf den Wert von
    ``ueberschrieben_durch`` lesen (kein Trigger für Relationship-Load).
    Dann darf der Sammel-Counter ÜBER alle Repository-SELECTs == 1 sein.
    """
    org_id, _ = _seed_org_with_status(db_session, n_pflichten=10)

    with _count_queries(db_session) as counts:
        rows = status_repo.get_by_org(db_session, org_id)
        # ID-Lesen darf keinen extra-Load triggern
        for r in rows:
            _ = r.ueberschrieben_durch
    assert counts["n"] == 1, (
        f"Default get_by_org sollte genau 1 SELECT machen, war: {counts['n']}"
    )


def test_get_by_org_with_user_override_selectinload_two_queries(db_session):
    """Mit ``with_user_override=True``: 2 SELECTs (Status + User-IN-Liste).

    Anschließend kann ``row.user_override.email`` für JEDE Override-Zeile
    ohne weiteren Query gelesen werden — N+1 ist vermieden.
    """
    org_id, _ = _seed_org_with_status(db_session, n_pflichten=20)

    with _count_queries(db_session) as counts:
        rows = status_repo.get_by_org(db_session, org_id, with_user_override=True)
        # Verifizieren: alle User-Override-Mails sind ohne extra-Query lesbar.
        emails = []
        for r in rows:
            if r.ueberschrieben_durch is not None:
                assert r.user_override is not None
                emails.append(r.user_override.email)

    assert len(emails) > 0, "Test-Seed sollte mind. eine Override-Zeile haben"
    assert counts["n"] == 2, (
        "Mit selectinload sollte get_by_org 2 SELECTs machen (Status + User-IN), "
        f"war: {counts['n']} — Statements: {counts['statements']}"
    )


# ── B) Composite-Indexe + 200-Pflichten-Lookup < 100 ms ──────────────────────


def test_composite_indexes_exist_on_org_pflicht_status(db_session):
    """Die in 0051 (resp. Modell __table_args__) deklarierten Indexe
    existieren im Schema."""
    insp = inspect(db_session.get_bind())
    names = {ix["name"] for ix in insp.get_indexes("org_pflicht_status")}
    assert "ix_org_pflicht_status_org_pflicht" in names, (
        f"ix_org_pflicht_status_org_pflicht fehlt — vorhanden: {names}"
    )
    assert "ix_org_pflicht_status_org_quelle" in names, (
        f"ix_org_pflicht_status_org_quelle fehlt — vorhanden: {names}"
    )


def test_get_by_org_200_pflichten_under_100ms(db_session):
    """get_by_org mit 200 Pflichten + selectinload < 100ms wand-zeit."""
    org_id, _ = _seed_org_with_status(db_session, n_pflichten=200)

    # Cold-Run nicht messen — SQLite-in-memory cached die Pages sowieso,
    # aber konsistent zur Erwartung machen wir EINEN Warm-Lauf vorab.
    _ = status_repo.get_by_org(db_session, org_id, with_user_override=True)

    t0 = time.perf_counter()
    rows = status_repo.get_by_org(db_session, org_id, with_user_override=True)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert len(rows) == 200
    assert elapsed_ms < 100.0, (
        f"get_by_org/200 Pflichten dauerte {elapsed_ms:.1f}ms, SLO ist <100ms"
    )


def test_get_single_lookup_uses_org_pflicht_index_sqlite(db_session):
    """SQLite EXPLAIN QUERY PLAN: get(org, pflicht) trifft den Composite-Index.

    Wenn der Planner stattdessen die Einzel-Indexe (org_id ODER pflicht_id)
    nimmt, wäre er bei 200 Zeilen pro Org noch schnell — sobald die Tabelle
    aber realistisch wächst (Mandantenfähigkeit, viele Orgs), zählt der
    Composite. Daher Hard-Assert auf den Index-Namen.
    """
    bind = db_session.get_bind()
    if bind.dialect.name != "sqlite":
        return  # Nur SQLite-spezifischer Plan-Check; Postgres-EXPLAIN ist anders.

    org_id, _ = _seed_org_with_status(db_session, n_pflichten=50)

    # ANALYZE versorgt den Planner mit Statistiken — auf SQLite ohne ANALYZE
    # nimmt er sonst gerne den UNIQUE-Index, was auch ok wäre, aber wir wollen
    # den expliziten Composite testen. Wir geben uns mit „irgendein passender
    # Composite-Index" zufrieden.
    db_session.execute(text("ANALYZE"))

    plan = db_session.execute(text(
        "EXPLAIN QUERY PLAN SELECT id FROM org_pflicht_status "
        "WHERE org_id = :o AND pflicht_id = :p"
    ), {"o": org_id, "p": "pf.0001"}).fetchall()

    plan_text = " | ".join(str(row) for row in plan)
    # Akzeptanz: ENTWEDER unser Composite ODER der UNIQUE-Index (uq_org_pflicht)
    # — beide enthalten (org_id, pflicht_id) und beide bedienen den Lookup
    # optimal. Was wir VERHINDERN wollen: dass NUR ein Einzel-Index genutzt wird.
    acceptable = (
        "ix_org_pflicht_status_org_pflicht" in plan_text
        or "uq_org_pflicht" in plan_text
        or "sqlite_autoindex_org_pflicht_status" in plan_text  # UNIQUE-Auto
    )
    assert acceptable, f"Plan nutzt keinen Composite-Index: {plan_text}"
