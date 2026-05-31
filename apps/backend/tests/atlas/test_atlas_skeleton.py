"""Smoke-Tests fürs N1+N2-Skelett. Volle Tests kommen mit Issues #245-#248.

Diese Tests stellen sicher, dass:
- die Module importierbar sind
- die Inferenz-Engine mit synthetischen Pflichten/Profilen die richtigen
  Status-Vorschläge ableitet
- der Atlas-Filter geltungsbereich-Matching korrekt rechnet
"""
import pytest

from app.atlas.models import (
    Geltungsbereich, InferenceResult, InferenzRegel, OrgProfil,
    Pflicht, PflichtArt, PflichtInhalt, Quelle, StatusVorschlag,
)
from app.atlas.filter import AtlasFilter
from app.atlas.inference import InferenceEngine
from app.atlas.loader import AtlasRepository

from datetime import date


def make_pflicht(
    pid: str = "test-pflicht",
    branche: list[str] | None = None,
    min_ma: int | None = None,
    max_ma: int | None = None,
    bundesland: str | list[str] = "alle",
    inferenz: list[dict] | None = None,
) -> Pflicht:
    return Pflicht(
        id=pid,
        titel="Test-Pflicht",
        kategorie="arbeitsschutz",
        quelle=Quelle(
            gesetz="Test-Gesetz", link="https://example.com",
            abgerufen=date(2026, 5, 31),
        ),
        geltungsbereich=Geltungsbereich(
            branche=branche or ["pflege-ambulant"],
            groesse={k: v for k, v in [("min_beschaeftigte", min_ma), ("max_beschaeftigte", max_ma)] if v is not None},
            bundesland=bundesland,
        ),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS,
            beschreibung="Test-Beschreibung mit genug Zeichen",
            verantwortlich=["inhaber"],
            frequenz="jaehrlich",
        ),
        inferenz=[InferenzRegel(**r) for r in (inferenz or [])],
    )


# ─── Filter-Tests ─────────────────────────────────────────────────────────────

class TestAtlasFilter:
    def setup_method(self):
        repo = AtlasRepository(atlas_path=None)  # Tests fügen Pflichten manuell ein
        repo.pflichten_by_id = {}
        self.filter = AtlasFilter(repo)

    def test_branche_match(self):
        p = make_pflicht(branche=["pflege-ambulant"])
        profil = OrgProfil(branche=["pflege-ambulant"])
        ok, unvollstaendig = self.filter.matches(p, profil)
        assert ok and not unvollstaendig

    def test_branche_no_match(self):
        p = make_pflicht(branche=["pflege-stationaer"])
        profil = OrgProfil(branche=["pflege-ambulant"])
        ok, _ = self.filter.matches(p, profil)
        assert not ok

    def test_groesse_min_21_filtered_out_for_15ma(self):
        p = make_pflicht(min_ma=21)
        profil = OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=15)
        ok, _ = self.filter.matches(p, profil)
        assert not ok

    def test_groesse_min_21_matches_25ma(self):
        p = make_pflicht(min_ma=21)
        profil = OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=25)
        ok, _ = self.filter.matches(p, profil)
        assert ok

    def test_bundesland_alle_matches(self):
        p = make_pflicht(bundesland="alle")
        profil = OrgProfil(branche=["pflege-ambulant"], bundesland=["NW"])
        ok, _ = self.filter.matches(p, profil)
        assert ok

    def test_bundesland_nrw_only(self):
        p = make_pflicht(bundesland=["NW"])
        ok_nrw, _ = self.filter.matches(p, OrgProfil(branche=["pflege-ambulant"], bundesland=["NW"]))
        ok_by, _ = self.filter.matches(p, OrgProfil(branche=["pflege-ambulant"], bundesland=["BY"]))
        assert ok_nrw and not ok_by

    def test_profil_unvollstaendig_markiert(self):
        p = make_pflicht(min_ma=21)
        profil = OrgProfil(branche=["pflege-ambulant"])  # min_beschaeftigte=None
        ok, unvollstaendig = self.filter.matches(p, profil)
        assert ok and unvollstaendig


# ─── Inference-Engine-Tests ───────────────────────────────────────────────────

class TestInferenceEngine:
    def setup_method(self):
        self.engine = InferenceEngine()

    def test_schwellenwert_gte_lte(self):
        """Klassiker: Sicherheitsbeauftragte ab 21 MA."""
        p = make_pflicht(
            pid="dguv-v1-§20-sib",
            inferenz=[
                {"wenn": {"groesse.min_beschaeftigte": {"gte": 21}},
                 "dann": {"status_vorschlag": "erforderlich", "begruendung": "Ab 21 MA"}},
                {"wenn": {"groesse.max_beschaeftigte": {"lte": 20}},
                 "dann": {"status_vorschlag": "nicht-erforderlich", "begruendung": "Unter 21 MA"}},
            ],
        )
        # 25 MA → erforderlich
        r = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=25, groesse_max_beschaeftigte=25))
        assert r is not None and r.status_vorschlag == StatusVorschlag.ERFORDERLICH
        # 15 MA → nicht-erforderlich
        r = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=15, groesse_max_beschaeftigte=15))
        assert r is not None and r.status_vorschlag == StatusVorschlag.NICHT_ERFORDERLICH

    def test_in_operator_branche(self):
        p = make_pflicht(
            pid="aki-pflicht",
            inferenz=[
                {"wenn": {"branche": {"in": ["intensivpflege-ambulant"]}},
                 "dann": {"status_vorschlag": "erforderlich", "begruendung": "AKI-only"}},
                {"wenn": {"branche": {"not_in": ["intensivpflege-ambulant"]}},
                 "dann": {"status_vorschlag": "nicht-erforderlich", "begruendung": "Kein AKI"}},
            ],
        )
        r1 = self.engine.evaluate(p, OrgProfil(branche=["intensivpflege-ambulant"]))
        assert r1.status_vorschlag == StatusVorschlag.ERFORDERLICH
        r2 = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"]))
        assert r2.status_vorschlag == StatusVorschlag.NICHT_ERFORDERLICH

    def test_direktwert_eq_implicit(self):
        p = make_pflicht(
            pid="btm-pflicht",
            inferenz=[
                {"wenn": {"org.btm_behandlung": True},
                 "dann": {"status_vorschlag": "erforderlich", "begruendung": "BtM-Klient"}},
                {"wenn": {"org.btm_behandlung": False},
                 "dann": {"status_vorschlag": "anlassbezogen-spaeter", "begruendung": "Aktuell kein BtM"}},
            ],
        )
        r = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"], org_btm_behandlung=True))
        assert r.status_vorschlag == StatusVorschlag.ERFORDERLICH

    def test_first_match_wins(self):
        """Reihenfolge: spezifischere Bedingung zuerst."""
        p = make_pflicht(
            pid="gefstoff",
            inferenz=[
                {"wenn": {"groesse.min_beschaeftigte": {"lte": 0}},
                 "dann": {"status_vorschlag": "anlassbezogen-spaeter", "begruendung": "Solo"}},
                {"wenn": {"groesse.min_beschaeftigte": {"gte": 1}},
                 "dann": {"status_vorschlag": "erforderlich", "begruendung": "Ab 1 MA"}},
            ],
        )
        r = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=0))
        assert r.status_vorschlag == StatusVorschlag.ANLASSBEZOGEN_SPAETER
        r2 = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=5))
        assert r2.status_vorschlag == StatusVorschlag.ERFORDERLICH

    def test_profil_luecke_kein_match(self):
        """Wenn Profil-Feld fehlt, matched die Regel nicht."""
        p = make_pflicht(
            pid="schwanger-pflicht",
            inferenz=[
                {"wenn": {"org.nicht_existentes_feld": True},
                 "dann": {"status_vorschlag": "erforderlich", "begruendung": "Test"}},
            ],
        )
        r = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"]))
        assert r is None  # keine Regel matcht

    def test_no_inferenz_no_result(self):
        p = make_pflicht(pid="leer")
        r = self.engine.evaluate(p, OrgProfil(branche=["pflege-ambulant"]))
        assert r is None
