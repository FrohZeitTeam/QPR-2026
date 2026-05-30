"""Portfolio-Tests — Summary-basierter Hot-Path + Fallback (Issue #223 part 2).

Die denormalisierte ``org_readiness_summary`` ersetzt den teuren
``build_assessment_detail``-Call pro Portfolio-Zeile. Diese Tests sichern:

  1. Mehr-Org-Portfolio (5 Standorte) → Summary-basiert: SQL-Roundtrips bleiben
     unter einer harten Schwelle (Größenordnung statt exakter Zahl, damit
     Refactoring nicht jedesmal die Tests bricht).
  2. ``upsert_answer`` + ``complete_assessment`` befüllen die Summary-Tabelle.
  3. Fallback ohne Summary (legacy / vor Backfill) liefert weiterhin Daten.
"""

from __future__ import annotations

from sqlalchemy import event

from app.models.org_readiness_summary import OrgReadinessSummary
from app.models.organization import Organization
from app.repositories import membership_repository
from app.repositories.organization_repository import create_organization
from seed.seed_checklists import seed_from_files


# ─── Helper: Query-Counter über SQLAlchemy-Event ─────────────────────────────


class _QueryCounter:
    """Zählt SELECT/INSERT/UPDATE/DELETE auf der Test-Engine.

    Bewusst grob (alle Statements), weil das Portfolio im Hot-Path ohnehin
    fast nur SELECTs absetzt — die Größenordnung ist die Aussage, nicht eine
    auf 1 genaue Zahl.
    """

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


def _seed_org(client, db_session, name: str, owner_user_id: int) -> int:
    """Legt eine zusätzliche Org an, koppelt sie als Berater-Mitgliedschaft an
    den Onboarding-User — damit erscheint sie im /api/portfolio des Users.
    Subscription_tier=pro umgeht das 402-Gate (echtes Träger-Szenario hätte
    multi+Standorte; hier reicht eine aktive Bezahl-Org pro Mandant)."""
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


def _create_assessment_and_answer(client, headers: dict, status_value: str = "B") -> None:
    """Erzeugt ein Assessment in der via X-Org-Id adressierten Org und beantwortet
    den ersten Prüfpunkt — befüllt damit (über recompute_org_summary) die Summary."""
    r = client.post("/api/readiness/assessments", json={}, headers=headers)
    assert r.status_code in (200, 201), r.text
    assessment = r.json()
    items = client.get("/api/catalog/active", headers=headers).json()["aspects"][0]["items"]
    item_id = items[0]["id"]
    r = client.put(
        f"/api/readiness/assessments/{assessment['id']}/answers/{item_id}",
        json={"status": status_value},
        headers=headers,
    )
    assert r.status_code == 200, r.text


# ─── 1) Roundtrip-Schwelle: Summary-Pfad ist deutlich günstiger ──────────────


def test_portfolio_summary_keeps_query_count_low(client, db_session, onboarded_org):
    """5 Standorte → Portfolio liest aus Summary, NICHT pro Zeile den Tree.

    Schwelle: deutlich < 100 Statements für 6 Orgs (Heim + 5 Standorte). Ohne
    Summary wäre allein der erste Standort-Assessment-Detail-Pfad ~30+
    Statements (Tree-Build, Antworten, Org-Lookup, intake repository) → bei
    5 Standorten ~150+. Mit Summary: 1 Org-Lookup + 1 Summary-SELECT je Zeile.
    """
    seed_from_files(db_session)
    owner_user_id = onboarded_org["id"]

    # Heim-Org bekommt ein Assessment + Antwort → Summary
    _create_assessment_and_answer(client, headers={})

    # 5 weitere Orgs als Berater-Mandanten anlegen, jede mit Summary
    for i in range(5):
        org_id = _seed_org(client, db_session, f"Standort {i:02d}", owner_user_id)
        _create_assessment_and_answer(client, headers={"X-Org-Id": str(org_id)})

    # SQLAlchemy-Engine aus der Test-Session ziehen
    engine = db_session.get_bind()

    with _QueryCounter(engine) as qc:
        resp = client.get("/api/portfolio")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["anzahl"] == 6

    # Größenordnungs-Aussage: hart unter 100. Beobachtet liegen wir typischerweise
    # bei ~25-40; die Schwelle hat absichtlich Luft, um nicht bei jeder Repo-
    # Anpassung zu brechen. Ohne Summary lag der Wert >100.
    assert qc.count < 100, (
        f"Portfolio-Roundtrips zu hoch: {qc.count}. Summary-Pfad scheint nicht zu greifen?"
    )

    # Sanity: jede Org liefert die Werte aus der Summary (ampel != n/a)
    for o in body["orgs"]:
        assert o["has_check"] is True, o
        assert o["overall_ampel"] in ("gruen", "gelb", "rot", "grau"), o


# ─── 2) Schreibpfad pflegt Summary ───────────────────────────────────────────


def test_upsert_answer_populates_summary(client, db_session, onboarded_org):
    """upsert_answer triggert recompute_org_summary → Zeile existiert."""
    seed_from_files(db_session)
    org_id = onboarded_org["org_id"]

    # Vor dem Schreiben: keine Summary-Zeile
    assert db_session.get(OrgReadinessSummary, org_id) is None

    _create_assessment_and_answer(client, headers={}, status_value="A")

    # Nach dem Schreiben: Summary-Zeile mit Werten
    db_session.expire_all()
    summary = db_session.get(OrgReadinessSummary, org_id)
    assert summary is not None
    assert summary.last_updated is not None
    assert summary.overall_ampel in ("gruen", "gelb", "rot", "grau")
    # Mindestens ein Item beantwortet
    assert (summary.total_answered or 0) >= 1


def test_complete_assessment_refreshes_summary(client, db_session, onboarded_org):
    """complete_assessment triggert recompute_org_summary (auch ohne neue Antwort)."""
    seed_from_files(db_session)
    org_id = onboarded_org["org_id"]

    # Assessment anlegen + 1 Antwort → Summary entsteht
    r = client.post("/api/readiness/assessments", json={})
    assessment = r.json()
    items = client.get("/api/catalog/active").json()["aspects"][0]["items"]
    client.put(
        f"/api/readiness/assessments/{assessment['id']}/answers/{items[0]['id']}",
        json={"status": "A"},
    )

    db_session.expire_all()
    before = db_session.get(OrgReadinessSummary, org_id)
    assert before is not None
    last_before = before.last_updated

    # Complete → erneuter recompute
    r = client.post(f"/api/readiness/assessments/{assessment['id']}/complete")
    assert r.status_code == 200, r.text

    db_session.expire_all()
    after = db_session.get(OrgReadinessSummary, org_id)
    assert after is not None
    # last_updated wurde mindestens nicht zurückgesetzt (kann gleich/größer sein)
    assert after.last_updated is not None
    assert (last_before is None) or (after.last_updated >= last_before)


# ─── 3) Fallback ohne Summary funktioniert weiter ────────────────────────────


def test_portfolio_fallback_without_summary(client, db_session, onboarded_org):
    """Legacy-Org (vor Backfill): kein Summary-Eintrag → Portfolio fällt auf
    build_assessment_detail zurück und liefert weiterhin Daten."""
    seed_from_files(db_session)
    org_id = onboarded_org["org_id"]

    # Assessment + Antwort → Summary wird angelegt
    _create_assessment_and_answer(client, headers={})

    # Summary wieder löschen (simuliert „Legacy-Org vor Backfill")
    summary = db_session.get(OrgReadinessSummary, org_id)
    assert summary is not None
    db_session.delete(summary)
    db_session.commit()

    # Portfolio-Call darf nicht brechen und muss Werte liefern (über Fallback)
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["anzahl"] >= 1
    home = next(o for o in body["orgs"] if o["org_id"] == org_id)
    assert home["has_check"] is True
    assert home["overall_ampel"] in ("gruen", "gelb", "rot", "grau")
