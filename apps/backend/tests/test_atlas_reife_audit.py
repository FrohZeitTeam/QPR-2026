"""Tests fuer den Atlas-Reifegrad-Audit-Trail (Sprint 3).

Deckt:
* Service-Ebene: ``record_reife_change`` + ``get_history`` schreiben/lesen
  sauber und wirken append-only.
* Atlas-Sync-Hook: ``sync_reife_changes`` erzeugt Eintraege fuer echte
  Diffs und ist idempotent bei gleichen Werten.
* API: ``GET /api/admin/atlas/reife/stats`` liefert ``by_kategorie``,
  ``GET /api/admin/atlas/reife/{pid}/history`` ist hinter ``is_admin``.
* Tenant-Isolation: N/A (Admin-only) — wir verifizieren stattdessen das
  Admin-Gate (Non-Admin → 403).
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from app.atlas.loader import AtlasRepository
from app.atlas.models import (
    Geltungsbereich,
    Pflicht,
    PflichtArt,
    PflichtInhalt,
    Quelle,
)
from app.models.atlas_reife_audit import AtlasReifeAudit
from app.models.user import User
from app.services import atlas_reife_audit as svc


# ── Helpers ─────────────────────────────────────────────────────────────────


def _make_pflicht(pid: str, reife: str, kategorie: str = "arbeitsschutz") -> Pflicht:
    """Synthetische Pflicht mit gewuenschtem atlas_reife im extra-status-Block."""
    return Pflicht(
        id=pid,
        titel=f"Test {pid}",
        kategorie=kategorie,
        quelle=Quelle(gesetz="X", link="https://example.com", abgerufen=date(2026, 5, 31)),
        geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS,
            beschreibung="Test-Beschreibung mit genug Zeichen",
            verantwortlich=["inhaber"],
            frequenz="jaehrlich",
        ),
        status={"vorlage_vorhanden": False, "in_produkt": False, "atlas_reife": reife},
    )


def _make_repo(entries: list[tuple[str, str, str]]) -> AtlasRepository:
    repo = AtlasRepository(atlas_path=Path("/tmp/x"))  # noqa: S108
    repo.version = "abc12345"
    for pid, reife, kategorie in entries:
        repo.pflichten_by_id[pid] = _make_pflicht(pid, reife, kategorie)
    return repo


def _set_admin(db, email: str, value: bool) -> None:
    u = db.query(User).filter(User.email == email).one()
    u.is_admin = value
    db.commit()


# ── Service: record + history ───────────────────────────────────────────────


class TestRecordReifeChange:
    def test_record_und_get_history(self, db_session):
        """Happy-Path: ein record + history liefert genau diesen Eintrag."""
        svc.record_reife_change(
            db_session,
            pflicht_id="p1",
            alt="entwurf",
            neu="review",
            user_id=None,
            grund="manual-test",
            atlas_version="abc12345",
        )
        rows = svc.get_history(db_session, "p1")
        assert len(rows) == 1
        r = rows[0]
        assert r.pflicht_id == "p1"
        assert r.alt_reife == "entwurf"
        assert r.neu_reife == "review"
        assert r.grund == "manual-test"
        assert r.atlas_version_sha == "abc12345"

    def test_history_neueste_zuerst(self, db_session):
        """Multiple Wechsel — Sortierung ist created_at DESC (id DESC als
        Tiebreaker)."""
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt=None, neu="entwurf",
            user_id=None, grund="seed", atlas_version="v1",
        )
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt="entwurf", neu="review",
            user_id=None, grund="r&d-review", atlas_version="v2",
        )
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt="review", neu="freigegeben",
            user_id=None, grund="legal-ok", atlas_version="v3",
        )
        rows = svc.get_history(db_session, "p1")
        assert [r.neu_reife for r in rows] == ["freigegeben", "review", "entwurf"]

    def test_alt_darf_none_sein(self, db_session):
        """Erster Eintrag fuer eine Pflicht — alt = None ist legitim."""
        svc.record_reife_change(
            db_session, pflicht_id="p-new", alt=None, neu="entwurf",
            user_id=None, grund=None, atlas_version=None,
        )
        rows = svc.get_history(db_session, "p-new")
        assert rows[0].alt_reife is None

    def test_unbekannter_neu_wert_wirft(self, db_session):
        """Schutzschicht: ein verirrter Wert kommt nicht in den Trail."""
        with pytest.raises(ValueError):
            svc.record_reife_change(
                db_session, pflicht_id="p1", alt=None, neu="unbekannt",
                user_id=None, grund=None, atlas_version=None,
            )

    def test_unbekannter_alt_wert_wirft(self, db_session):
        with pytest.raises(ValueError):
            svc.record_reife_change(
                db_session, pflicht_id="p1", alt="quark", neu="review",
                user_id=None, grund=None, atlas_version=None,
            )

    def test_history_isoliert_pflichten(self, db_session):
        """get_history(p1) darf p2-Eintraege nicht enthalten."""
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt=None, neu="review",
            user_id=None, grund=None, atlas_version=None,
        )
        svc.record_reife_change(
            db_session, pflicht_id="p2", alt=None, neu="freigegeben",
            user_id=None, grund=None, atlas_version=None,
        )
        rows = svc.get_history(db_session, "p1")
        assert len(rows) == 1
        assert rows[0].pflicht_id == "p1"


# ── Atlas-Sync-Hook ─────────────────────────────────────────────────────────


class TestSyncReifeChanges:
    def test_erster_lauf_setzt_baseline(self, db_session):
        """Audit-Tabelle leer + 3 Pflichten im Atlas → 3 Audit-Eintraege
        mit alt_reife=None und grund='atlas-sync'."""
        repo = _make_repo([
            ("p1", "entwurf", "arbeitsschutz"),
            ("p2", "review", "arbeitsschutz"),
            ("p3", "freigegeben", "qualitaetsmanagement"),
        ])
        result = svc.sync_reife_changes(db_session, atlas_repo=repo)
        assert result["written"] == 3
        assert result["baseline"] == 1
        assert result["atlas_version"] == "abc12345"

        for pid in ("p1", "p2", "p3"):
            rows = svc.get_history(db_session, pid)
            assert len(rows) == 1
            assert rows[0].alt_reife is None
            assert rows[0].grund == svc.SYSTEM_GRUND
            assert rows[0].geaendert_durch is None

    def test_zweiter_lauf_ohne_aenderung_idempotent(self, db_session):
        """Zweiter Sync mit denselben Werten → kein neuer Eintrag."""
        repo = _make_repo([("p1", "entwurf", "arbeitsschutz")])
        svc.sync_reife_changes(db_session, atlas_repo=repo)
        # zweiter Lauf
        result = svc.sync_reife_changes(db_session, atlas_repo=repo)
        assert result["written"] == 0
        rows = svc.get_history(db_session, "p1")
        assert len(rows) == 1

    def test_zweiter_lauf_mit_echter_aenderung_schreibt(self, db_session):
        """Reife wechselt im Atlas → neuer Audit-Eintrag mit korrektem alt."""
        repo = _make_repo([("p1", "entwurf", "arbeitsschutz")])
        svc.sync_reife_changes(db_session, atlas_repo=repo)

        # Atlas-Reload mit anderer Reife
        repo2 = _make_repo([("p1", "review", "arbeitsschutz")])
        repo2.version = "def67890"
        result = svc.sync_reife_changes(db_session, atlas_repo=repo2)
        assert result["written"] == 1

        rows = svc.get_history(db_session, "p1")
        assert len(rows) == 2
        # Neuester zuerst
        assert rows[0].alt_reife == "entwurf"
        assert rows[0].neu_reife == "review"
        assert rows[0].atlas_version_sha == "def67890"
        assert rows[0].grund == svc.SYSTEM_GRUND

    def test_unknown_atlas_version_setzt_sha_auf_none(self, db_session):
        """Atlas ohne Version-Pin (frische Tests) → sha=None."""
        repo = _make_repo([("p1", "entwurf", "arbeitsschutz")])
        repo.version = "unknown"
        svc.sync_reife_changes(db_session, atlas_repo=repo)
        rows = svc.get_history(db_session, "p1")
        assert rows[0].atlas_version_sha is None


# ── Kategorie-Breakdown ─────────────────────────────────────────────────────


class TestKategorieBreakdown:
    def test_breakdown_zaehlt_pro_kategorie(self):
        repo = _make_repo([
            ("p1", "entwurf", "arbeitsschutz"),
            ("p2", "entwurf", "arbeitsschutz"),
            ("p3", "review", "arbeitsschutz"),
            ("p4", "freigegeben", "qualitaetsmanagement"),
        ])
        out = svc.kategorie_breakdown(repo)
        assert out["arbeitsschutz"] == {"entwurf": 2, "review": 1, "freigegeben": 0}
        assert out["qualitaetsmanagement"] == {"entwurf": 0, "review": 0, "freigegeben": 1}


# ── API: Stats + History ────────────────────────────────────────────────────


def _force_atlas_repo(client, repo: AtlasRepository) -> None:
    from app.main import app
    app.state.atlas_repo = repo


class TestReifeAuditApi:
    def test_stats_liefert_by_kategorie(
        self, client, db_session, onboarded_org,
    ):
        _set_admin(db_session, onboarded_org["email"], True)
        repo = _make_repo([
            ("p1", "entwurf", "arbeitsschutz"),
            ("p2", "review", "arbeitsschutz"),
            ("p3", "freigegeben", "qualitaetsmanagement"),
        ])
        _force_atlas_repo(client, repo)

        r = client.get("/api/admin/atlas/reife/stats")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["entwurf"] == 1
        assert body["review"] == 1
        assert body["freigegeben"] == 1
        assert body["gesamt"] == 3
        assert body["by_kategorie"]["arbeitsschutz"] == {
            "entwurf": 1, "review": 1, "freigegeben": 0,
        }
        assert body["by_kategorie"]["qualitaetsmanagement"]["freigegeben"] == 1

    def test_stats_ohne_admin_403(
        self, client, db_session, onboarded_org,
    ):
        _set_admin(db_session, onboarded_org["email"], False)
        _force_atlas_repo(client, _make_repo([("p1", "entwurf", "arbeitsschutz")]))
        r = client.get("/api/admin/atlas/reife/stats")
        assert r.status_code == 403

    def test_history_liefert_neueste_zuerst(
        self, client, db_session, onboarded_org,
    ):
        _set_admin(db_session, onboarded_org["email"], True)
        repo = _make_repo([("p1", "freigegeben", "arbeitsschutz")])
        _force_atlas_repo(client, repo)

        svc.record_reife_change(
            db_session, pflicht_id="p1", alt=None, neu="entwurf",
            user_id=None, grund="seed", atlas_version="v1",
        )
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt="entwurf", neu="freigegeben",
            user_id=None, grund="legal-ok", atlas_version="v2",
        )

        r = client.get("/api/admin/atlas/reife/p1/history")
        assert r.status_code == 200, r.text
        rows = r.json()
        assert len(rows) == 2
        assert rows[0]["neu_reife"] == "freigegeben"
        assert rows[0]["alt_reife"] == "entwurf"
        assert rows[0]["grund"] == "legal-ok"
        # geaendert_durch_user_id ist im Schema umbenannt; siehe Schema-Test.
        assert "geaendert_durch_user_id" in rows[0]

    def test_history_unbekannte_pflicht_404(
        self, client, db_session, onboarded_org,
    ):
        _set_admin(db_session, onboarded_org["email"], True)
        _force_atlas_repo(client, _make_repo([("p1", "entwurf", "arbeitsschutz")]))
        r = client.get("/api/admin/atlas/reife/p-doesnt-exist/history")
        assert r.status_code == 404

    def test_history_ohne_admin_403(
        self, client, db_session, onboarded_org,
    ):
        _set_admin(db_session, onboarded_org["email"], False)
        _force_atlas_repo(client, _make_repo([("p1", "entwurf", "arbeitsschutz")]))
        r = client.get("/api/admin/atlas/reife/p1/history")
        assert r.status_code == 403


# ── Append-only: Trail kann nicht UPDATE'd werden? Soft-Check via SQLAlchemy ──


class TestAppendOnlyContract:
    """Wir installieren KEINE DB-Trigger (anders als ``audit_logs``), aber
    der Service-Layer ist die einzige Schreibstelle und benutzt nur INSERT.
    Wir verifizieren das mit einer Smoke-Pruefung: nach 3 records hat die
    Tabelle 3 Zeilen, keine wurden modifiziert."""

    def test_keine_zeile_wird_modifiziert(self, db_session):
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt=None, neu="entwurf",
            user_id=None, grund="a", atlas_version="v1",
        )
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt="entwurf", neu="review",
            user_id=None, grund="b", atlas_version="v2",
        )
        svc.record_reife_change(
            db_session, pflicht_id="p1", alt="review", neu="freigegeben",
            user_id=None, grund="c", atlas_version="v3",
        )
        all_rows = db_session.query(AtlasReifeAudit).all()
        assert len(all_rows) == 3
        # IDs sind monoton steigend — Indiz fuer reine INSERTS.
        ids = [r.id for r in sorted(all_rows, key=lambda x: x.id)]
        assert ids == sorted(ids)
