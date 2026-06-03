"""Integration-Tests gegen den echten qm-research-Snapshot (Issue #245).

Lädt apps/backend/atlas/ und validiert die volle Atlas-Pipeline mit realen
Pflichten + Profil-Vocabulary. Im Gegensatz zu test_atlas_skeleton.py
(synthetische Pflichten) prüft das hier die End-to-End-Integration.
"""
from pathlib import Path

import pytest

from app.atlas import (
    AtlasFilter, InferenceEngine, OrgProfil, StatusVorschlag, load_atlas,
)


ATLAS_PATH = Path(__file__).resolve().parents[2] / "atlas"

requires_atlas = pytest.mark.skipif(
    not (ATLAS_PATH / "pflichten" / "_schema.json").exists(),
    reason="Atlas-Snapshot fehlt unter apps/backend/atlas/ — sync_atlas.sh laufen lassen",
)


@requires_atlas
class TestAtlasLoader:
    def test_loads_minimum_200_pflichten(self):
        repo = load_atlas(strict=False)  # Schnellpfad — wir wollen counten
        assert len(repo.pflichten) >= 200, f"Erwartet >=200 Pflichten, gefunden {len(repo.pflichten)}"

    def test_master_und_aliase_getrennt(self):
        # ADR 0005: master_pflichten ist live-gefiltert (review+freigegeben).
        # Fuer den Aliase-vs.-Master-Vergleich brauchen wir den vollen Pool.
        repo = load_atlas(strict=False, reife_filter_mode="all")
        master = repo.master_pflichten
        aliases = [p for p in repo.pflichten if p.alias_of is not None]
        assert len(master) + len(aliases) == len(repo.pflichten)
        assert len(aliases) >= 10, "Erwartet mindestens 10 Dedup-Aliase"

    def test_profil_vocabulary_geladen(self):
        repo = load_atlas(strict=False)
        assert repo.profil_vocabulary
        assert "geltungsbereich" in repo.profil_vocabulary
        assert "org" in repo.profil_vocabulary

    def test_version_pin_vorhanden(self):
        repo = load_atlas(strict=False)
        assert repo.version != "unknown"
        assert repo.version_meta.get("schema_version") == "0.2.0"


@requires_atlas
class TestAtlasFilterIntegration:
    def setup_method(self):
        # ADR 0005: 'all' damit Filter-Asserts ueber die Vollmenge der Pflichten
        # laufen — der Reife-Filter ist hier nicht das Pruef-Subjekt.
        self.repo = load_atlas(strict=False, reife_filter_mode="all")
        self.filter = AtlasFilter(self.repo)

    def test_nrw_gmbh_ambulant_25ma(self):
        """Realer Standard-Pflegedienst — sollte Mehrheit der Pflichten relevant haben."""
        profil = OrgProfil(
            rechtsform="GmbH",
            groesse_min_beschaeftigte=25,
            groesse_max_beschaeftigte=25,
            branche=["pflege-ambulant"],
            bundesland=["NW"],
            leistung=["sgb-xi", "sgb-v-haeusliche-krankenpflege"],
        )
        relevante = self.filter.relevante_pflichten(profil)
        # 25-MA-Pflegedienst hat sehr breites Profil → Großteil der Pflichten greift.
        # Tieferes Filtern entsteht durch Inferenz-Engine (N2), nicht durch N1.
        # Obergrenze = Anzahl Master-Pflichten (nach v0.3.0-Sync ~240, wächst);
        # fremd-Bundesland-Pflichten (z.B. §75-VF anderer Länder) werden korrekt ausgefiltert.
        gesamt_master = len(self.filter.repo.master_pflichten)
        assert 100 <= len(relevante) <= gesamt_master, (
            f"Erwartet 100..{gesamt_master} für 25-MA-Dienst, gefunden {len(relevante)}"
        )

    def test_solo_selbststaendig_weniger_als_voll_besetzter_dienst(self):
        """Solo-Selbstständig hat WENIGER relevante Pflichten als 25-MA-Dienst —
        weil Pflichten mit min_beschaeftigte>0 entfallen."""
        solo = OrgProfil(
            rechtsform="Einzelunternehmen",
            groesse_min_beschaeftigte=0, groesse_max_beschaeftigte=0,
            branche=["pflege-ambulant"], bundesland=["BY"], leistung=["sgb-xi"],
        )
        voll = OrgProfil(
            rechtsform="GmbH",
            groesse_min_beschaeftigte=25, groesse_max_beschaeftigte=25,
            branche=["pflege-ambulant"], bundesland=["BY"], leistung=["sgb-xi"],
        )
        r_solo = self.filter.relevante_pflichten(solo)
        r_voll = self.filter.relevante_pflichten(voll)
        assert len(r_solo) < len(r_voll), \
            f"Solo ({len(r_solo)}) sollte weniger Pflichten haben als 25-MA-Dienst ({len(r_voll)})"

    def test_spezialsegment_aki_anders_als_mainstream(self):
        """Intensivpflege-ambulant hat eigene Pflichten (AKI-RL) zusätzlich zu Mainstream —
        gleichzeitig entfällt manches Mainstream-Spezifische."""
        mainstream = OrgProfil(
            rechtsform="GmbH", groesse_min_beschaeftigte=15, groesse_max_beschaeftigte=15,
            branche=["pflege-ambulant"], bundesland=["NW"], leistung=["sgb-xi"],
        )
        aki = OrgProfil(
            rechtsform="GmbH", groesse_min_beschaeftigte=15, groesse_max_beschaeftigte=15,
            branche=["intensivpflege-ambulant"], bundesland=["NW"], leistung=["sgb-xi"],
        )
        r_main = {fp.pflicht.id for fp in self.filter.relevante_pflichten(mainstream)}
        r_aki = {fp.pflicht.id for fp in self.filter.relevante_pflichten(aki)}
        # Symmetrische Differenz ist nicht leer (jede Branche hat eigene Pflichten)
        assert r_main != r_aki, "AKI und Mainstream sollten nicht identisches Set haben"


@requires_atlas
class TestInferenceIntegration:
    def setup_method(self):
        # ADR 0005: 'all' — Inferenz-Tests pruefen Datenqualitaet aller
        # Pflichten, nicht nur der live-sichtbaren.
        self.repo = load_atlas(strict=False, reife_filter_mode="all")
        self.filter = AtlasFilter(self.repo)
        self.engine = InferenceEngine()

    def test_tier_a_pflichten_haben_inferenz(self):
        """Alle 30 Tier-A-Pflichten haben Inferenz-Regeln (Welle 1+2+3)."""
        with_inferenz = [p for p in self.repo.master_pflichten if p.inferenz]
        assert len(with_inferenz) >= 200, f"Erwartet >=200 Master mit Inferenz, gefunden {len(with_inferenz)}"

    def test_inference_pipeline_25ma_gmbh_nrw(self):
        """End-to-End: Filter + Inferenz für realen Dienst — soll viele 'erforderlich' liefern."""
        profil = OrgProfil(
            rechtsform="GmbH",
            groesse_min_beschaeftigte=25,
            groesse_max_beschaeftigte=25,
            branche=["pflege-ambulant"],
            bundesland=["NW"],
            leistung=["sgb-xi", "sgb-v-haeusliche-krankenpflege"],
            org_btm_behandlung=False,
            org_medizinprodukte_eigenbestand=False,
            org_dienst_kfz=True,
            org_eigene_geschaeftsraeume=True,
        )
        relevante = self.filter.relevante_pflichten(profil)
        results = []
        for fp in relevante:
            r = self.engine.evaluate(fp.pflicht, profil)
            if r is not None:
                results.append(r)
        assert len(results) >= 30, f"Erwartet >=30 mit Status-Vorschlag, gefunden {len(results)}"
        erforderlich = [r for r in results if r.status_vorschlag == StatusVorschlag.ERFORDERLICH]
        assert len(erforderlich) >= 15, f"Erwartet >=15 erforderlich, gefunden {len(erforderlich)}"
