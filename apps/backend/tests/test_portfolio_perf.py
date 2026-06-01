"""Performance-Tests Portfolio (Issue #108) — Bulk-Load statt N+1.

Der Portfolio-Endpoint sah früher pro Org ein db.get(Organization) + ein
db.get(OrgReadinessSummary). Bei einem Träger mit 20 Standorten waren das
40 Round-Trips, dazu pro Org ohne Summary noch ein list_assessments +
build_assessment_detail (Tree-Build, dutzend zusätzliche Selects). Bei
fünf Standorten lag der Endpoint locker bei 150+ Statements und damit
weit über dem 500-ms-Budget auf Postgres.

Diese Tests sichern den Bulk-Load-Pfad ab:

  1. Wandtaktzeit für 6 Orgs (Heim + 5 Standorte) bleibt < 500 ms auch
     auf langsamen CI-Runnern (Test läuft auf SQLite in-memory — die echte
     Belastung kommt aus dem Tree-Build-Fallback, nicht aus der DB).
  2. Statement-Count skaliert NICHT linear mit der Org-Anzahl: 6 Orgs ↔
     11 Orgs darf höchstens +1-2 Org-Statements kosten (= konstante Anzahl
     Bulk-SELECTs unabhängig von Org-Anzahl).
"""

from __future__ import annotations

import time

from sqlalchemy import event

from app.repositories import membership_repository
from app.repositories.organization_repository import create_organization
from seed.seed_checklists import seed_from_files


# ─── Helper (parallel zu test_portfolio.py, hier bewusst dupliziert, damit
# beide Test-Dateien unabhängig refaktorierbar bleiben) ──────────────────────


class _QueryCounter:
    def __init__(self, engine):
        self.engine = engine
        self.count = 0
        self._listener = None

    def __enter__(self):
        def _on_execute(conn, cursor, statement, parameters, context, executemany):
            self.count += 1
        self._listener = _on_execute
        event.listen(self.engine, "before_cursor_execute", _on_execute)
        return self

    def __exit__(self, exc_type, exc, tb):
        event.remove(self.engine, "before_cursor_execute", self._listener)
        return False


def _seed_org(db_session, name: str, owner_user_id: int) -> int:
    org = create_organization(
        db_session, name=name, pruefteil="1a", subscription_tier="pro",
    )
    membership_repository.create(
        db_session,
        user_id=owner_user_id,
        org_id=org.id,
        role="berater",
        is_primary=False,
    )
    db_session.commit()
    return org.id


def _create_assessment_and_answer(client, headers: dict) -> None:
    r = client.post("/api/readiness/assessments", json={}, headers=headers)
    assert r.status_code in (200, 201), r.text
    assessment = r.json()
    items = client.get("/api/catalog/active", headers=headers).json()["aspects"][0]["items"]
    r = client.put(
        f"/api/readiness/assessments/{assessment['id']}/answers/{items[0]['id']}",
        json={"status": "B"},
        headers=headers,
    )
    assert r.status_code == 200, r.text


# ─── 1) Wandtaktzeit-Budget: 6 Orgs in < 500 ms ──────────────────────────────


def test_portfolio_5_plus_orgs_under_500ms(client, db_session, onboarded_org):
    """Mindestens 5 Orgs (+ Heim = 6) in deutlich unter 500 ms.

    Schwelle bewusst grosszuegig: SQLite in-memory ist deutlich schneller
    als Postgres unter Last; 500 ms ist die Issue-Grenze. Wir laufen
    typischerweise bei 50-150 ms — wenn der Wert in die Naehe von 500 ms
    kommt, ist N+1 zurueck."""
    seed_from_files(db_session)
    owner_user_id = onboarded_org["id"]

    _create_assessment_and_answer(client, headers={})
    for i in range(5):
        org_id = _seed_org(db_session, f"Standort {i:02d}", owner_user_id)
        _create_assessment_and_answer(client, headers={"X-Org-Id": str(org_id)})

    # Warm-up: einmal aufrufen, damit Caches/Imports aus der Messung sind.
    client.get("/api/portfolio")

    t0 = time.perf_counter()
    resp = client.get("/api/portfolio")
    elapsed_ms = (time.perf_counter() - t0) * 1000

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["anzahl"] == 6, body
    assert elapsed_ms < 500, (
        f"Portfolio mit 6 Orgs dauerte {elapsed_ms:.1f} ms — Bulk-Load gebrochen?"
    )


# ─── 2) Statement-Count skaliert ~konstant, nicht linear ─────────────────────


def test_portfolio_query_count_scales_constant(client, db_session, onboarded_org):
    """Statement-Anzahl muss zwischen 6 und 11 Orgs nahezu gleich bleiben.

    Mit Bulk-Load sind es 3 SELECTs unabhaengig von der Org-Anzahl
    (Orgs, Summaries, Assessment-Fallback). Mit der alten N+1-Schleife waren
    es 2*N — bei 11 Orgs also 22 statt 3."""
    seed_from_files(db_session)
    owner_user_id = onboarded_org["id"]

    _create_assessment_and_answer(client, headers={})
    for i in range(5):
        org_id = _seed_org(db_session, f"Standort {i:02d}", owner_user_id)
        _create_assessment_and_answer(client, headers={"X-Org-Id": str(org_id)})

    engine = db_session.get_bind()
    with _QueryCounter(engine) as qc6:
        resp = client.get("/api/portfolio")
        assert resp.status_code == 200
        assert resp.json()["anzahl"] == 6
    count_6 = qc6.count

    # Fuenf weitere Orgs anlegen → insgesamt 11
    for i in range(5, 10):
        org_id = _seed_org(db_session, f"Standort {i:02d}", owner_user_id)
        _create_assessment_and_answer(client, headers={"X-Org-Id": str(org_id)})

    with _QueryCounter(engine) as qc11:
        resp = client.get("/api/portfolio")
        assert resp.status_code == 200
        assert resp.json()["anzahl"] == 11
    count_11 = qc11.count

    # Plus 5 Orgs darf hoechstens ein paar zusaetzliche Statements kosten
    # (Membership-Iteration + Bulk-Selects). Linear (2*N) waere +10 — wir
    # erlauben < +5 als harte Bulk-Load-Garantie.
    delta = count_11 - count_6
    assert delta < 5, (
        f"Statement-Count nicht konstant: 6 Orgs={count_6}, 11 Orgs={count_11} "
        f"(Delta {delta}). Bulk-Load gebrochen?"
    )
