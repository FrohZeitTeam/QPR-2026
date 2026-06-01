"""Tests für Issues #249 (Compliance-Score) + #250 (Calendar-Auto-Gen).

Zwei Layer:
- Service-Level mit fake AtlasRepository (deterministisch, schnell)
- Endpoint-Level gegen echten Atlas (Tenant-Isolation, 503-Pfad)
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable

import pytest

from app.atlas.loader import AtlasRepository
from app.atlas.models import (
    Geltungsbereich, Pflicht, PflichtArt, PflichtInhalt, Quelle,
)
from app.models.organization import Organization
from app.models.user import User
from app.repositories import org_pflicht_status_repository as status_repo
from app.services.calendar_generator import generate_calendar_for_org
from app.services.compliance_score import calculate_org_score


ATLAS_PATH = Path(__file__).resolve().parent.parent / "atlas"
requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/",
)


# ─── Test-Helfer: Fake-AtlasRepository mit kuratierten Pflichten ────────────

def _quelle() -> Quelle:
    return Quelle(
        gesetz="Test-Gesetz",
        paragraph="§ 1",
        link="https://example.test/",
        abgerufen=date(2026, 1, 1),
    )


def _pflicht(
    id: str,
    *,
    titel: str | None = None,
    frequenz: str = "jaehrlich",
    art: PflichtArt = PflichtArt.DOKUMENTATION,
    verantwortlich: list[str] | None = None,
    branche: list[str] | None = None,
) -> Pflicht:
    return Pflicht(
        id=id,
        titel=titel or f"Pflicht {id}",
        kategorie="test",
        quelle=_quelle(),
        geltungsbereich=Geltungsbereich(branche=branche or ["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=art,
            beschreibung=f"Beschreibung {id}",
            verantwortlich=verantwortlich or ["inhaber"],
            frequenz=frequenz,
        ),
        # ADR 0005: master_pflichten filtert auf atlas_reife in
        # {review, freigegeben}. Ohne diesen Block würden Test-Pflichten als
        # 'entwurf' eingestuft und durch den Live-Filter fallen.
        status={"atlas_reife": "freigegeben"},
    )


def _fake_repo(pflichten: Iterable[Pflicht]) -> AtlasRepository:
    repo = AtlasRepository(atlas_path=Path("/nonexistent"))
    for p in pflichten:
        repo.pflichten_by_id[p.id] = p
    repo.profil_vocabulary = {}
    repo.version = "test"
    return repo


def _org_id(db, onboarded_org) -> int:
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    return user.org_id


# ─── Compliance-Score (Issue #249) ──────────────────────────────────────────

class TestComplianceScoreService:
    def test_keine_status_ergibt_0_prozent(self, db_session, onboarded_org):
        """Frische Org ohne Inferenz-Lauf → score=0 (alle 'offen')."""
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([
            _pflicht("p1"), _pflicht("p2"), _pflicht("p3"),
        ])
        result = calculate_org_score(repo, db_session, org_id)
        assert result["score_prozent"] == 0
        assert result["relevante_pflichten"] == 3
        assert result["erfuellte_pflichten"] == 0
        assert result["status_verteilung"]["offen"] == 3

    def test_alle_erfuellt_ergibt_100_prozent(self, db_session, onboarded_org):
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([_pflicht("p1"), _pflicht("p2")])
        for pid in ("p1", "p2"):
            status_repo.upsert(
                db_session, org_id=org_id, pflicht_id=pid,
                status="erfuellt", status_quelle="manuell",
            )
        db_session.commit()
        result = calculate_org_score(repo, db_session, org_id)
        assert result["score_prozent"] == 100
        assert result["erfuellte_pflichten"] == 2
        assert result["bewertbare_pflichten"] == 2

    def test_gemischter_score_korrekt(self, db_session, onboarded_org):
        """4 Pflichten: 1 erfuellt, 1 erforderlich, 1 nicht-erforderlich (neutral),
        1 ohne Status (offen). Nenner = 4 - 1 = 3, Zaehler = 1 → 33%."""
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([
            _pflicht("p1"), _pflicht("p2"), _pflicht("p3"), _pflicht("p4"),
        ])
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="p1",
                           status="erfuellt", status_quelle="manuell")
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="p2",
                           status="erforderlich", status_quelle="inferenz")
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="p3",
                           status="nicht-erforderlich", status_quelle="inferenz")
        db_session.commit()

        result = calculate_org_score(repo, db_session, org_id)
        # 1/3 = 33.33 → 33
        assert result["score_prozent"] == 33
        assert result["bewertbare_pflichten"] == 3  # 4 - 1 neutral
        assert result["erfuellte_pflichten"] == 1
        verteilung = result["status_verteilung"]
        assert verteilung["erfuellt"] == 1
        assert verteilung["erforderlich"] == 1
        assert verteilung["nicht-erforderlich"] == 1
        assert verteilung["offen"] == 1

    def test_klaerung_noetig_zaehlt_neutral(self, db_session, onboarded_org):
        """klaerung-noetig darf den Score nicht drücken (unbestimmt)."""
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([_pflicht("p1"), _pflicht("p2")])
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="p1",
                           status="erfuellt", status_quelle="manuell")
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="p2",
                           status="klaerung-noetig", status_quelle="inferenz")
        db_session.commit()
        result = calculate_org_score(repo, db_session, org_id)
        # 1 erfuellt / (2 - 1 klaerung) = 100%
        assert result["score_prozent"] == 100
        assert result["bewertbare_pflichten"] == 1

    def test_branchen_median_und_vergleich(self, db_session, onboarded_org):
        """Branchen-Median-Mock ist gesetzt, vergleich-String plausibel."""
        org_id = _org_id(db_session, onboarded_org)
        # Eine Pflicht, erfuellt → score=100. Median pflege-ambulant=64.
        repo = _fake_repo([_pflicht("p1")])
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="p1",
                           status="erfuellt", status_quelle="manuell")
        db_session.commit()
        result = calculate_org_score(repo, db_session, org_id)
        assert result["branchen_median"] == 64  # pflege-ambulant Mock-Wert
        assert "besser-als-median" in result["vergleich"]
        assert "36" in result["vergleich"]  # 100 - 64

    def test_score_ignoriert_status_fuer_nicht_relevante_pflichten(
        self, db_session, onboarded_org,
    ):
        """Status für eine Pflicht, die NICHT mehr im Atlas-Filter ist (z.B.
        nach Profil-Änderung), darf den Score nicht beeinflussen."""
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([_pflicht("p1")])
        # Status für eine 'geisterhafte' Pflicht
        status_repo.upsert(db_session, org_id=org_id, pflicht_id="ghost",
                           status="erfuellt", status_quelle="manuell")
        db_session.commit()
        result = calculate_org_score(repo, db_session, org_id)
        # p1 ist relevant, hat keinen Status → 0
        assert result["score_prozent"] == 0
        assert result["relevante_pflichten"] == 1
        # ghost taucht NICHT in verteilung auf
        assert "erfuellt" not in result["status_verteilung"]


# ─── Calendar-Auto-Gen (Issue #250) ─────────────────────────────────────────

class TestCalendarGeneratorService:
    def test_explizite_naechste_pruefung_erzeugt_richtige_mahnungen(
        self, db_session, onboarded_org,
    ):
        """Pflicht mit naechste_pruefung in 80 Tagen → 60+30+faellig (90 raus,
        weil 80<90; mahn_date wäre dann -10 Tage in der Vergangenheit)."""
        org_id = _org_id(db_session, onboarded_org)
        today = date(2026, 6, 1)
        faellig = today + timedelta(days=80)
        repo = _fake_repo([_pflicht("p1", frequenz="jaehrlich")])
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="p1",
            status="erforderlich", status_quelle="inferenz",
            naechste_pruefung=faellig,
        )
        db_session.commit()

        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=180, today=today,
        )
        typen = [e.mahn_typ for e in entries]
        # 60+30+faellig sind alle innerhalb [today, today+180]
        # 90tage wäre at today-10 → vergangen → filtered out
        assert "90tage" not in typen
        assert "60tage" in typen
        assert "30tage" in typen
        assert "faellig" in typen

    def test_anlassbezogen_und_kontinuierlich_keine_eintraege(
        self, db_session, onboarded_org,
    ):
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([
            _pflicht("p-anlass", frequenz="anlassbezogen"),
            _pflicht("p-kont", frequenz="kontinuierlich"),
            _pflicht("p-week", frequenz="woechentlich"),  # MVP-Skip
            _pflicht("p-once", frequenz="einmalig"),
        ])
        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=365,
        )
        assert entries == []

    def test_horizon_days_filtert_eintraege(self, db_session, onboarded_org):
        """horizon_days=30 → Pflicht mit Fälligkeit in 150 Tagen darf NICHTS
        produzieren (frühestes mahn_date wäre 60tage = +90 → außerhalb)."""
        org_id = _org_id(db_session, onboarded_org)
        today = date(2026, 6, 1)
        faellig = today + timedelta(days=150)
        repo = _fake_repo([_pflicht("p1")])
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="p1",
            status="erforderlich", status_quelle="inferenz",
            naechste_pruefung=faellig,
        )
        db_session.commit()
        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=30, today=today,
        )
        assert entries == []

    def test_horizon_days_inkludiert_30tage_mahnung(
        self, db_session, onboarded_org,
    ):
        """horizon_days=30, Fälligkeit in 30 Tagen → genau 30tage-Mahnung
        ist heute fällig (mahn_date == today). Dazu kommt: in 30 Tagen ist
        die eigentliche Fälligkeit, ebenfalls innerhalb des Horizonts."""
        org_id = _org_id(db_session, onboarded_org)
        today = date(2026, 6, 1)
        repo = _fake_repo([_pflicht("p1")])
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="p1",
            status="erforderlich", status_quelle="inferenz",
            naechste_pruefung=today + timedelta(days=30),
        )
        db_session.commit()
        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=30, today=today,
        )
        typen = {e.mahn_typ for e in entries}
        # 30tage liegt heute, faellig liegt in 30 Tagen — beide innerhalb [today, today+30]
        assert "30tage" in typen
        assert "faellig" in typen

    def test_frequenz_schaetzung_wenn_kein_status(self, db_session, onboarded_org):
        """Ohne expliziten naechste_pruefung: Frequenz 'monatlich' → +30
        Tage → erzeugt mindestens den faellig-Eintrag im Horizon."""
        org_id = _org_id(db_session, onboarded_org)
        today = date(2026, 6, 1)
        repo = _fake_repo([_pflicht("p1", frequenz="monatlich")])
        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=60, today=today,
        )
        # +30 ist in 30 Tagen → faellig + 30tage (90/60 sind negativ)
        assert any(e.mahn_typ == "faellig" for e in entries)
        assert any(e.mahn_typ == "30tage" for e in entries)

    def test_nicht_erforderlich_pflichten_werden_ignoriert(
        self, db_session, onboarded_org,
    ):
        org_id = _org_id(db_session, onboarded_org)
        repo = _fake_repo([_pflicht("p1", frequenz="jaehrlich")])
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="p1",
            status="nicht-erforderlich", status_quelle="inferenz",
        )
        db_session.commit()
        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=365,
        )
        assert entries == []

    def test_sortiert_nach_faellig_am(self, db_session, onboarded_org):
        org_id = _org_id(db_session, onboarded_org)
        today = date(2026, 6, 1)
        repo = _fake_repo([
            _pflicht("p-spaet"), _pflicht("p-frueh"),
        ])
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="p-spaet",
            status="erforderlich", status_quelle="inferenz",
            naechste_pruefung=today + timedelta(days=150),
        )
        status_repo.upsert(
            db_session, org_id=org_id, pflicht_id="p-frueh",
            status="erforderlich", status_quelle="inferenz",
            naechste_pruefung=today + timedelta(days=30),
        )
        db_session.commit()
        entries = generate_calendar_for_org(
            repo, db_session, org_id, horizon_days=200, today=today,
        )
        dates = [e.faellig_am for e in entries]
        assert dates == sorted(dates)


# ─── Endpoint-Tests ────────────────────────────────────────────────────────

def _ensure_atlas_loaded(client):
    from app.atlas import load_atlas
    if getattr(client.app.state, "atlas_repo", None) is None:
        try:
            client.app.state.atlas_repo = load_atlas(strict=False)
        except Exception:
            client.app.state.atlas_repo = None


def _force_atlas_none(client):
    client.app.state.atlas_repo = None


class TestScoreEndpoint:
    def test_503_wenn_atlas_nicht_geladen(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.get("/api/cockpit/atlas/score")
        assert r.status_code == 503

    @requires_atlas
    def test_liefert_score_struktur(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/score")
        assert r.status_code == 200, r.text
        body = r.json()
        for key in (
            "score_prozent", "relevante_pflichten", "bewertbare_pflichten",
            "erfuellte_pflichten", "status_verteilung", "branchen_median",
            "vergleich",
        ):
            assert key in body
        assert 0 <= body["score_prozent"] <= 100
        assert 0 <= body["branchen_median"] <= 100

    @requires_atlas
    def test_tenant_isolation(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        """Org A erfüllt eine Pflicht manuell; Org B's Score wird davon
        nicht beeinflusst."""
        _ensure_atlas_loaded(client)
        _ensure_atlas_loaded(second_org_client)

        # Org A: Inferenz + alle Status auf erfuellt setzen
        client.post("/api/cockpit/atlas/inferenz-run")
        db_session.expire_all()
        user_a = db_session.query(User).filter(
            User.email == onboarded_org["email"]
        ).one()
        rows_a = status_repo.get_by_org(db_session, user_a.org_id)
        for row in rows_a:
            status_repo.override(
                db_session, org_id=user_a.org_id, pflicht_id=row.pflicht_id,
                status="erfuellt", user_id=user_a.id, grund="Test",
            )
        db_session.commit()

        score_a = client.get("/api/cockpit/atlas/score").json()
        score_b = second_org_client.get("/api/cockpit/atlas/score").json()
        # B hat keine Inferenz laufen lassen → 0% (alle „offen")
        assert score_b["score_prozent"] == 0
        # A hat die inferenz-evaluierten Pflichten auf erfuellt — Score deutlich >0
        # (kann nicht 100 sein, da nicht-evaluierte Pflichten ohne Inferenz-Regeln
        # weiter als „offen" zählen, siehe ADR 0004 Grundprinzip 2).
        assert score_a["score_prozent"] > 0
        assert score_a["score_prozent"] > score_b["score_prozent"]
        # Sanity-Check: Verteilungen sind klar verschieden
        assert score_a["status_verteilung"].get("erfuellt", 0) > 0
        assert score_b["status_verteilung"].get("erfuellt", 0) == 0


class TestCalendarEndpoint:
    def test_503_wenn_atlas_nicht_geladen(self, client, onboarded_org):
        _force_atlas_none(client)
        r = client.get("/api/cockpit/atlas/calendar")
        assert r.status_code == 503

    @requires_atlas
    def test_liefert_liste(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        r = client.get("/api/cockpit/atlas/calendar?horizon_days=180")
        assert r.status_code == 200, r.text
        body = r.json()
        assert isinstance(body, list)
        # Standard-ambulanter Pflegedienst sollte mind. eine Pflicht mit
        # konkreter Frequenz haben → mind. ein Calendar-Eintrag
        # (Falls Atlas wirklich nur anlassbezogene Pflichten hat — defensiv)
        if body:
            entry = body[0]
            assert "pflicht_id" in entry
            assert "titel" in entry
            assert "faellig_am" in entry
            assert entry["mahn_typ"] in ("faellig", "30tage", "60tage", "90tage")

    @requires_atlas
    def test_horizon_parameter_grenze(self, client, onboarded_org):
        _ensure_atlas_loaded(client)
        # 0 ist invalid (ge=1)
        r = client.get("/api/cockpit/atlas/calendar?horizon_days=0")
        assert r.status_code == 422

    @requires_atlas
    def test_tenant_isolation(
        self, client, db_session, onboarded_org, second_org_client,
    ):
        """Pflicht-Fälligkeit in Org A darf nicht in Org B's Kalender erscheinen."""
        _ensure_atlas_loaded(client)
        _ensure_atlas_loaded(second_org_client)

        # Org A: Inferenz + naechste_pruefung auf eine spezifische Pflicht
        client.post("/api/cockpit/atlas/inferenz-run")
        db_session.expire_all()
        user_a = db_session.query(User).filter(
            User.email == onboarded_org["email"]
        ).one()
        rows_a = status_repo.get_by_org(db_session, user_a.org_id)
        assert rows_a
        target = rows_a[0].pflicht_id
        status_repo.upsert(
            db_session, org_id=user_a.org_id, pflicht_id=target,
            status="erforderlich", status_quelle="manuell",
            naechste_pruefung=date.today() + timedelta(days=10),
        )
        db_session.commit()

        cal_a = client.get("/api/cockpit/atlas/calendar?horizon_days=20").json()
        cal_b = second_org_client.get(
            "/api/cockpit/atlas/calendar?horizon_days=20"
        ).json()
        # In A's Kalender ist target mit faellig in 10 Tagen
        a_target_entries = [e for e in cal_a if e["pflicht_id"] == target]
        assert a_target_entries, "Org A sollte target in calendar haben"
        # Org B kann dieselbe pflicht_id aus dem Atlas haben, ABER nicht mit
        # der spezifischen Org-A-naechste_pruefung. Wenn vorhanden, dann
        # über frequenz-Schätzung — datum würde dann anders ausfallen.
        b_target_entries = [e for e in cal_b if e["pflicht_id"] == target]
        if b_target_entries:
            a_dates = {e["faellig_am"] for e in a_target_entries}
            b_dates = {e["faellig_am"] for e in b_target_entries}
            # Org-A-spezifisches Datum darf nicht in Org B's Kalender auftauchen
            target_a_date = (date.today() + timedelta(days=10)).isoformat()
            assert target_a_date not in b_dates, \
                "Cross-Tenant-Leak: Org-A-Fälligkeit in Org-B-Kalender"
