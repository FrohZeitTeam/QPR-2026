"""Review-Follow-ups für Issues #249+#250.

- Score=None wenn nicht bewertbar (alle neutral) → vergleich='nicht-bewertbar'
- Score=None wenn 0 relevante Pflichten
- Calendar: überfällige Pflichten (faellig_am < today) — dokumentiertes Verhalten
- Calendar: 90-Tage-Boundary (faellig_am == today + 90 → 90tage-Mahnung exakt)
- Calendar: halbjaehrlich + alle-2/3/5-jahre — Pfade ausserhalb der bisherigen Tests
"""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest

from app.atlas.models import (
    Geltungsbereich, OrgProfil, Pflicht, PflichtArt, PflichtInhalt, Quelle,
)
from app.atlas.loader import AtlasRepository
from app.services.calendar_generator import generate_calendar_for_org
from app.services.compliance_score import _vergleich_string, calculate_org_score


def _make_pflicht(pid: str, frequenz: str = "jaehrlich") -> Pflicht:
    return Pflicht(
        id=pid, titel=f"Test {pid}", kategorie="arbeitsschutz",
        quelle=Quelle(gesetz="X", link="https://example.com", abgerufen=date(2026, 5, 31)),
        geltungsbereich=Geltungsbereich(branche=["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS, beschreibung="Test-Beschreibung lang genug",
            verantwortlich=["inhaber"], frequenz=frequenz,
        ),
        # ADR-0005: ohne status-Block faellt _reife_of auf 'entwurf' zurueck und
        # repo.master_pflichten (= Basis von AtlasFilter.relevante_pflichten,
        # Score und Kalender) filtert die Pflicht heraus. Diese Test-Pflichten
        # sollen LIVE/relevant sein → explizit review setzen (Pflicht hat
        # extra="allow", der status-Block landet im pydantic-extra).
        status={"atlas_reife": "review"},
    )


def _fake_repo(pflichten: list[Pflicht]) -> AtlasRepository:
    repo = AtlasRepository(atlas_path=None)
    repo.pflichten_by_id = {p.id: p for p in pflichten}
    return repo


class TestScoreNichtBewertbar:
    def test_vergleich_string_none_score_liefert_nicht_bewertbar(self):
        assert _vergleich_string(None, 64) == "nicht-bewertbar"
        assert _vergleich_string(None, 0) == "nicht-bewertbar"

    def test_vergleich_string_normal(self):
        assert _vergleich_string(80, 64) == "besser-als-median-um-16-prozentpunkte"
        assert _vergleich_string(50, 64) == "schlechter-als-median-um-14-prozentpunkte"
        assert _vergleich_string(64, 64) == "median"

    def test_score_none_wenn_alle_neutral(self, db_session, onboarded_org):
        from app.models.organization import Organization
        from app.repositories import org_pflicht_status_repository as status_repo

        org = db_session.query(Organization).first()
        # Bauen wir einen fake Atlas mit 3 Pflichten — alle ambulant relevant
        repo = _fake_repo([
            _make_pflicht("p1"), _make_pflicht("p2"), _make_pflicht("p3"),
        ])
        # Alle 3 als nicht-erforderlich markieren
        for pid in ["p1", "p2", "p3"]:
            status_repo.upsert(db_session, org_id=org.id, pflicht_id=pid,
                               status="nicht-erforderlich", status_quelle="manuell")
        db_session.commit()

        result = calculate_org_score(repo, db_session, org.id)
        assert result["bewertbare_pflichten"] == 0
        assert result["score_prozent"] is None  # nicht 0!
        assert result["vergleich"] == "nicht-bewertbar"
        assert result["branchen_median_quelle"] == "mock"

    def test_score_none_wenn_0_relevante_pflichten(self, db_session, onboarded_org):
        from app.models.organization import Organization
        org = db_session.query(Organization).first()
        repo = _fake_repo([])  # leerer Atlas
        result = calculate_org_score(repo, db_session, org.id)
        assert result["relevante_pflichten"] == 0
        assert result["score_prozent"] is None
        assert result["vergleich"] == "nicht-bewertbar"


class TestCalendarBoundaryUndUeberfaellig:
    def test_90_tage_boundary_exakt(self, db_session, onboarded_org):
        """faellig_am == today + 90 → 90tage-Mahnung exakt heute."""
        from app.models.organization import Organization
        from app.repositories import org_pflicht_status_repository as status_repo

        org = db_session.query(Organization).first()
        repo = _fake_repo([_make_pflicht("boundary-test", frequenz="anlassbezogen")])
        # naechste_pruefung exakt 90 Tage in der Zukunft
        today = date(2026, 6, 1)
        status_repo.upsert(db_session, org_id=org.id, pflicht_id="boundary-test",
                           status="erforderlich", status_quelle="inferenz",
                           naechste_pruefung=today + timedelta(days=90))
        db_session.commit()

        entries = generate_calendar_for_org(repo, db_session, org.id, horizon_days=100, today=today)
        mahn_typen = {e.mahn_typ for e in entries if e.pflicht_id == "boundary-test"}
        # 90tage-Mahnung muss exakt heute liegen (mahn_date == today, >= today → inkludiert)
        assert "90tage" in mahn_typen
        assert "60tage" in mahn_typen
        assert "30tage" in mahn_typen

    def test_ueberfaellige_pflicht_verschwindet_aus_kalender_dokumentiert(self, db_session, onboarded_org):
        """Dokumentiert aktuelles Verhalten: überfällige Pflichten (faellig_am < today)
        haben kein gültiges Mahnungs-Datum mehr → fallen aus dem Kalender.
        FOLGE-ISSUE: überfällige Pflichten brauchen eigenen 'rot'-Bucket im UI."""
        from app.models.organization import Organization
        from app.repositories import org_pflicht_status_repository as status_repo

        org = db_session.query(Organization).first()
        repo = _fake_repo([_make_pflicht("ueberfaellig", frequenz="anlassbezogen")])
        today = date(2026, 6, 1)
        # naechste_pruefung in der Vergangenheit
        status_repo.upsert(db_session, org_id=org.id, pflicht_id="ueberfaellig",
                           status="erforderlich", status_quelle="inferenz",
                           naechste_pruefung=today - timedelta(days=10))
        db_session.commit()

        entries = generate_calendar_for_org(repo, db_session, org.id, horizon_days=180, today=today)
        ueberf = [e for e in entries if e.pflicht_id == "ueberfaellig"]
        # Aktuelles Verhalten: alle 4 Mahn-Daten liegen in der Vergangenheit → gefiltert
        assert ueberf == [], (
            "Aktuelles Verhalten: überfällige Pflichten verschwinden aus dem Kalender. "
            "TODO: Eigener 'rot/überfällig'-Bucket statt Filterung — dokumentiert in "
            "Reviewer-Befund."
        )


class TestCalendarFrequenzAliase:
    @pytest.mark.parametrize("freq,expected_days", [
        ("halbjaehrlich", 180),
        ("quartal", 90),
        ("quartalsweise", 90),  # Alias
        ("alle-2-jahre", 730),
        ("alle-3-jahre", 1095),
        ("alle-5-jahre", 1825),
    ])
    def test_estimate_faelligkeit(self, freq, expected_days):
        from app.services.calendar_generator import _estimate_faelligkeit
        today = date(2026, 6, 1)
        result = _estimate_faelligkeit(freq, today)
        assert result is not None
        assert (result - today).days == expected_days

    @pytest.mark.parametrize("freq", [
        "einmalig", "anlassbezogen", "kontinuierlich",
        "woechentlich", "taeglich",
    ])
    def test_skip_frequenzen_liefern_none(self, freq):
        from app.services.calendar_generator import _estimate_faelligkeit
        result = _estimate_faelligkeit(freq, date(2026, 6, 1))
        assert result is None

    def test_unbekannte_frequenz_loggt_warning(self, db_session, onboarded_org):
        """Drift-Schutz: neue Atlas-Frequenz wird gelogged, nicht silent geskippt."""
        import logging
        from unittest.mock import patch
        from app.models.organization import Organization

        org = db_session.query(Organization).first()
        # Pflicht mit unbekannter Frequenz
        repo = _fake_repo([_make_pflicht("drift-test", frequenz="alle-7-jahre")])

        # Robust gegen caplog/isEnabledFor-Fragilitaet (vgl. test_billing_mismatch_log):
        # in der vollen CI-Suite kann globaler Logging-State so verstellt sein, dass
        # logger.warning() intern short-circuited und caplog leer bleibt. Wir spitzeln
        # daher die Logger-Methode direkt. generate_calendar_for_org holt intern
        # logging.getLogger(__name__) == genau dieses Singleton.
        cal_logger = logging.getLogger("app.services.calendar_generator")
        with patch.object(cal_logger, "warning") as mock_warn:
            entries = generate_calendar_for_org(repo, db_session, org.id, horizon_days=180,
                                                 today=date(2026, 6, 1))

        # Pflicht ist im Kalender NICHT enthalten (Vokabular-Drift)
        assert all(e.pflicht_id != "drift-test" for e in entries)
        # Mindestens ein warning(), dessen Argumente die unbekannte Frequenz nennen.
        drift_warnings = [c for c in mock_warn.call_args_list if "alle-7-jahre" in str(c.args)]
        assert drift_warnings, f"Vokabular-Drift sollte WARNING erzeugen: {mock_warn.call_args_list}"
