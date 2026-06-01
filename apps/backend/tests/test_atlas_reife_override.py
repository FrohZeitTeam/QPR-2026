"""Tests fuer den Admin-Reife-Toggle (Sprint 3 — atlas_reife_override).

Endpoints unter ``/api/admin/atlas/reife/{pflicht_id}``:
* ``PUT``    setzt einen Override (mit Begruendung + Audit).
* ``DELETE`` loescht den Override (zurueck auf YAML-Wert).

Tests
-----
1) PUT setzt Override, ``GET /pflichten`` zeigt die neue effektive Reife.
2) DELETE entfernt den Override, Liste zeigt wieder YAML-Wert.
3) Pro Aenderung entsteht ein Audit-Eintrag (``atlas_reife_audit`` UND
   generischer ``audit_logs``-Row).
4) Non-Admin (is_admin=False) bekommt 403, ohne dass irgendetwas
   geschrieben wird.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.atlas.models import (
    Geltungsbereich,
    Pflicht,
    PflichtArt,
    PflichtInhalt,
    Quelle,
)
from app.models.atlas_reife_audit import AtlasReifeAudit
from app.models.atlas_reife_override import AtlasReifeOverride
from app.models.audit_log import AuditLog
from app.models.user import User


# ─── Fake-Atlas mit ein paar Pflichten ────────────────────────────────────────


def _make_pflicht(pid: str, reife: str) -> Pflicht:
    """Mini-Pflicht mit gesetztem ``status.atlas_reife``.

    ``Pflicht`` erlaubt ``extra='allow'`` — ``status`` ist KEIN Pydantic-Feld,
    aber der Atlas-Loader liest es ueber ``__pydantic_extra__`` (siehe
    ``_reife_of``). Wir reichen den Block daher als kwargs durch.
    """
    return Pflicht(
        id=pid,
        titel=f"Test {pid}",
        kategorie="arbeitsschutz",
        quelle=Quelle(
            gesetz="X",
            link="https://example.com",
            abgerufen=date(2026, 5, 31),
        ),
        geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS,
            beschreibung="Test-Beschreibung lang genug",
            verantwortlich=["inhaber"],
            frequenz="jaehrlich",
        ),
        status={"atlas_reife": reife},
    )


class _FakeRepo:
    """Minimaler Atlas-Repo-Ersatz fuer Admin-Tests.

    Implementiert exakt die Methoden, die der Admin-Endpoint anspricht
    (``get``, ``get_all_including_entwurf``, ``get_tier``,
    ``get_effective_reife``). Reife-Stats werden nicht benutzt — der
    Endpoint baut die Stats inzwischen lokal aus ``get_effective_reife``.
    """

    def __init__(self, pflichten: list[Pflicht]):
        self.pflichten_by_id = {p.id: p for p in pflichten}
        self.version = "test-sha"

    @property
    def pflichten(self):  # noqa: D401 - kein Doc noetig
        return list(self.pflichten_by_id.values())

    @property
    def master_pflichten(self):
        return [p for p in self.pflichten if p.alias_of is None]

    def get(self, pid: str):
        return self.pflichten_by_id.get(pid)

    def get_all_including_entwurf(self):
        return self.master_pflichten

    def get_tier(self, pid: str):
        return None

    def get_effective_reife(self, pid: str, override_map=None):
        # Spiegelt die echte AtlasRepository.get_effective_reife.
        if override_map and pid in override_map:
            return override_map[pid]
        p = self.pflichten_by_id.get(pid)
        if p is None:
            return "entwurf"
        extra = getattr(p, "__pydantic_extra__", None) or {}
        status_block = extra.get("status") if isinstance(extra, dict) else None
        if isinstance(status_block, dict):
            val = status_block.get("atlas_reife")
            if isinstance(val, str):
                return val
        return "entwurf"


@pytest.fixture()
def fake_atlas(client):
    """Bestueckt ``app.state.atlas_repo`` mit drei Test-Pflichten."""
    from app.main import app

    repo = _FakeRepo([
        _make_pflicht("p-entwurf", "entwurf"),
        _make_pflicht("p-review", "review"),
        _make_pflicht("p-freigegeben", "freigegeben"),
    ])
    app.state.atlas_repo = repo
    yield repo


def _set_admin(db, email: str, value: bool) -> None:
    u = db.query(User).filter(User.email == email).one()
    u.is_admin = value
    db.commit()


def _as_admin(db, onboarded_org) -> None:
    _set_admin(db, onboarded_org["email"], True)


# ─── PUT — Override setzen ────────────────────────────────────────────────────


class TestPutReifeOverride:
    def test_put_setzt_override_und_aendert_effektive_reife(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """PUT auf eine Entwurfs-Pflicht hebt die effektive Reife sofort an.

        Wir pruefen das ueber die Admin-Pflicht-Liste, die genau die
        effektive Reife liefert (Override IF EXISTS ELSE YAML)."""
        _as_admin(db_session, onboarded_org)

        # Vorher: Liste meldet 'entwurf' fuer p-entwurf.
        before = client.get("/api/admin/atlas/pflichten")
        assert before.status_code == 200
        row_before = next(r for r in before.json() if r["id"] == "p-entwurf")
        assert row_before["atlas_reife"] == "entwurf"

        # Override setzen.
        r = client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={
                "neue_reife": "freigegeben",
                "grund": "Juristin hat den Eintrag freigezeichnet.",
            },
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["pflicht_id"] == "p-entwurf"
        assert body["effektive_reife"] == "freigegeben"
        assert body["override_aktiv"] is True
        assert body["yaml_reife"] == "entwurf"

        # DB enthaelt genau eine Override-Zeile.
        rows = db_session.query(AtlasReifeOverride).all()
        assert len(rows) == 1
        assert rows[0].pflicht_id == "p-entwurf"
        assert rows[0].override_reife == "freigegeben"
        assert rows[0].grund.startswith("Juristin")

        # Pflichten-Liste meldet jetzt die neue effektive Reife.
        after = client.get("/api/admin/atlas/pflichten")
        row_after = next(r for r in after.json() if r["id"] == "p-entwurf")
        assert row_after["atlas_reife"] == "freigegeben"

    def test_reife_stats_respektiert_override(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """``GET /reife-stats`` zaehlt mit Overrides, nicht nach YAML."""
        _as_admin(db_session, onboarded_org)

        # Baseline: 1 entwurf, 1 review, 1 freigegeben.
        baseline = client.get("/api/admin/atlas/reife-stats").json()
        assert baseline["entwurf"] == 1
        assert baseline["review"] == 1
        assert baseline["freigegeben"] == 1
        assert baseline["gesamt"] == 3
        assert baseline["live_sichtbar"] == 2

        # Entwurf -> freigegeben heben.
        client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "freigegeben", "grund": "Review fertig."},
        )

        after = client.get("/api/admin/atlas/reife-stats").json()
        assert after["entwurf"] == 0
        assert after["freigegeben"] == 2
        assert after["live_sichtbar"] == 3

    def test_put_invalide_reife_422(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Eine unbekannte ``neue_reife`` muss 422 ergeben — kein stiller Bug."""
        _as_admin(db_session, onboarded_org)
        r = client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "kaputt", "grund": "trotzdem versuchen"},
        )
        assert r.status_code == 422
        assert db_session.query(AtlasReifeOverride).count() == 0

    def test_put_unbekannte_pflicht_404(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Unbekannte Pflicht-ID -> 404 (kein Override-Eintrag entsteht)."""
        _as_admin(db_session, onboarded_org)
        r = client.put(
            "/api/admin/atlas/reife/p-existiert-nicht",
            json={"neue_reife": "freigegeben", "grund": "Test"},
        )
        assert r.status_code == 404
        assert db_session.query(AtlasReifeOverride).count() == 0

    def test_put_zweimal_aktualisiert_bestehenden_override(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Bei wiederholtem PUT wird der existierende Override gehoben —
        UNIQUE-Constraint duerfte das nicht in 409 kippen."""
        _as_admin(db_session, onboarded_org)
        r1 = client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "review", "grund": "Erste Anhebung."},
        )
        assert r1.status_code == 200
        r2 = client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "freigegeben", "grund": "Zweite Anhebung."},
        )
        assert r2.status_code == 200
        assert r2.json()["effektive_reife"] == "freigegeben"
        assert db_session.query(AtlasReifeOverride).count() == 1


# ─── DELETE — Override loeschen ───────────────────────────────────────────────


class TestDeleteReifeOverride:
    def test_delete_loescht_override_und_faellt_auf_yaml_zurueck(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Nach DELETE meldet die Liste wieder den YAML-Wert."""
        _as_admin(db_session, onboarded_org)
        client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "freigegeben", "grund": "Setze."},
        )
        assert db_session.query(AtlasReifeOverride).count() == 1

        r = client.delete("/api/admin/atlas/reife/p-entwurf/override")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["override_aktiv"] is False
        assert body["effektive_reife"] == "entwurf"
        assert body["yaml_reife"] == "entwurf"

        assert db_session.query(AtlasReifeOverride).count() == 0

        # Liste meldet wieder YAML-Wert.
        rows = client.get("/api/admin/atlas/pflichten").json()
        assert next(r for r in rows if r["id"] == "p-entwurf")["atlas_reife"] == "entwurf"

    def test_delete_ohne_existierenden_override_ist_idempotent(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """DELETE darf 200 zurueckgeben, auch wenn vorher nichts da war."""
        _as_admin(db_session, onboarded_org)
        r = client.delete("/api/admin/atlas/reife/p-entwurf/override")
        assert r.status_code == 200
        assert r.json()["override_aktiv"] is False

    def test_delete_unbekannte_pflicht_404(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        _as_admin(db_session, onboarded_org)
        r = client.delete("/api/admin/atlas/reife/p-existiert-nicht/override")
        assert r.status_code == 404


# ─── Audit-Trail ─────────────────────────────────────────────────────────────


class TestAuditTrail:
    def test_put_erzeugt_zwei_audit_eintraege(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Pro PUT entstehen GENAU eine Reife-Audit-Zeile UND eine
        generische ``audit_logs``-Zeile mit Action ``atlas.reife_override.set``.
        """
        _as_admin(db_session, onboarded_org)
        r = client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "freigegeben", "grund": "Audit-Test."},
        )
        assert r.status_code == 200

        reife_audits = (
            db_session.query(AtlasReifeAudit)
            .filter(AtlasReifeAudit.pflicht_id == "p-entwurf")
            .all()
        )
        assert len(reife_audits) == 1
        a = reife_audits[0]
        # alt_reife = YAML-Wert (kein vorheriger Override) = 'entwurf'
        assert a.alt_reife == "entwurf"
        assert a.neu_reife == "freigegeben"
        assert a.grund == "Audit-Test."
        assert a.geaendert_durch is not None
        assert a.atlas_version_sha == "test-sha"

        generic = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "atlas.reife_override.set")
            .all()
        )
        assert len(generic) == 1
        assert generic[0].payload_json["pflicht_id"] == "p-entwurf"
        assert generic[0].payload_json["neu_reife"] == "freigegeben"
        assert generic[0].payload_json["alt_reife"] == "entwurf"

    def test_delete_erzeugt_audit_eintraege(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Auch DELETE schreibt sowohl in die Reife-Audit als auch generic."""
        _as_admin(db_session, onboarded_org)
        client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "freigegeben", "grund": "Initial."},
        )

        r = client.delete("/api/admin/atlas/reife/p-entwurf/override")
        assert r.status_code == 200

        reife_audits = (
            db_session.query(AtlasReifeAudit)
            .filter(AtlasReifeAudit.pflicht_id == "p-entwurf")
            .order_by(AtlasReifeAudit.id.asc())
            .all()
        )
        # Eine fuer PUT + eine fuer DELETE.
        assert len(reife_audits) == 2
        delete_audit = reife_audits[-1]
        assert delete_audit.alt_reife == "freigegeben"
        assert delete_audit.neu_reife == "entwurf"  # YAML-Wert
        assert "geloescht" in (delete_audit.grund or "").lower()

        generic_delete = (
            db_session.query(AuditLog)
            .filter(AuditLog.action == "atlas.reife_override.delete")
            .all()
        )
        assert len(generic_delete) == 1
        assert generic_delete[0].payload_json["alt_reife"] == "freigegeben"


# ─── Admin-Gate ──────────────────────────────────────────────────────────────


class TestAdminGate:
    def test_put_ohne_admin_flag_403(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        """Ein frisch onboardeter Inhaber (is_admin=False) bekommt 403 —
        kein Override-Eintrag, kein Audit."""
        _set_admin(db_session, onboarded_org["email"], False)
        r = client.put(
            "/api/admin/atlas/reife/p-entwurf",
            json={"neue_reife": "freigegeben", "grund": "Hack-Versuch"},
        )
        assert r.status_code == 403
        assert "Admin" in r.json()["detail"]

        assert db_session.query(AtlasReifeOverride).count() == 0
        assert db_session.query(AtlasReifeAudit).count() == 0
        assert (
            db_session.query(AuditLog)
            .filter(AuditLog.action.like("atlas.reife_override.%"))
            .count()
            == 0
        )

    def test_delete_ohne_admin_flag_403(
        self, client, db_session, onboarded_org, fake_atlas,
    ):
        _set_admin(db_session, onboarded_org["email"], False)
        r = client.delete("/api/admin/atlas/reife/p-entwurf/override")
        assert r.status_code == 403
