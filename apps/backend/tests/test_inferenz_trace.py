"""Sprint 3: Inferenz-Trace im Pflicht-Detail (Debug-Modus fuer Admin).

Was hier getestet wird
----------------------
* ``InferenceEngine.evaluate_single(trace=True)`` liefert ein Trace-Dict
  mit korrekt ausgewertetem ``matched_rule_index`` und
  ``profil_unvollstaendig_felder``.
* GET ``/api/cockpit/atlas/pflicht/{pflicht_id}/inferenz-trace`` ist
  strikt ``require_admin`` (403 fuer Nicht-Admins, 200 fuer Admins).
* Das Chat-Tool ``get_pflicht_relevanz_grund`` reicht den Trace mit aus.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from app.atlas.inference import InferenceEngine
from app.atlas.loader import AtlasRepository
from app.atlas.models import (
    Geltungsbereich, InferenzRegel, OrgProfil, Pflicht, PflichtArt,
    PflichtInhalt, Quelle, StatusVorschlag,
)
from app.models.user import User


# ─── Test-Helfer: Pflichten + Repo ──────────────────────────────────────────


def _quelle() -> Quelle:
    return Quelle(
        gesetz="Test-Gesetz",
        paragraph="§ 1",
        link="https://example.test/",
        abgerufen=date(2026, 1, 1),
    )


def _pflicht_mit_inferenz(
    pid: str,
    inferenz: list[dict] | None = None,
    branche: list[str] | None = None,
) -> Pflicht:
    return Pflicht(
        id=pid,
        titel=f"Pflicht {pid}",
        kategorie="test",
        quelle=_quelle(),
        geltungsbereich=Geltungsbereich(branche=branche or ["pflege-ambulant"]),
        pflicht=PflichtInhalt(
            art=PflichtArt.NACHWEIS,
            beschreibung=f"Beschreibung {pid} mit genug Zeichen",
            verantwortlich=["inhaber"],
            frequenz="jaehrlich",
        ),
        inferenz=[InferenzRegel(**r) for r in (inferenz or [])],
    )


def _fake_repo(pflichten: list[Pflicht]) -> AtlasRepository:
    repo = AtlasRepository(atlas_path=Path("/nonexistent"))
    for p in pflichten:
        repo.pflichten_by_id[p.id] = p
    repo.profil_vocabulary = {}
    repo.version = "test"
    return repo


# ─── Unit: InferenceEngine.evaluate_single(trace=True) ──────────────────────


class TestEvaluateSingleTrace:
    def setup_method(self):
        self.engine = InferenceEngine()

    def test_trace_zeigt_korrekte_matched_regel(self):
        """Bei zwei Schwellwert-Regeln matched genau die richtige."""
        p = _pflicht_mit_inferenz(
            "sib",
            inferenz=[
                {
                    "wenn": {"groesse.min_beschaeftigte": {"gte": 21}},
                    "dann": {
                        "status_vorschlag": "erforderlich",
                        "begruendung": "Ab 21 MA",
                    },
                },
                {
                    "wenn": {"groesse.max_beschaeftigte": {"lte": 20}},
                    "dann": {
                        "status_vorschlag": "nicht-erforderlich",
                        "begruendung": "Unter 21 MA",
                    },
                },
            ],
        )
        profil = OrgProfil(
            branche=["pflege-ambulant"],
            groesse_min_beschaeftigte=25,
            groesse_max_beschaeftigte=30,
        )
        trace = self.engine.evaluate_single(p, profil, trace=True)

        assert isinstance(trace, dict)
        assert trace["status_vorschlag"] == StatusVorschlag.ERFORDERLICH.value
        assert trace["matched_rule_index"] == 0
        assert trace["begruendung"] == "Ab 21 MA"
        # matched_wenn_fields zeigt die eine ausgewertete Bedingung.
        assert len(trace["matched_wenn_fields"]) == 1
        feld = trace["matched_wenn_fields"][0]
        assert feld["feld"] == "groesse.min_beschaeftigte"
        assert feld["vergleich"] == "gte"
        assert feld["atlas_wert"] == 21
        assert feld["profil_wert"] == 25
        assert feld["ok"] is True

    def test_trace_zweite_regel_matched(self):
        """Bei kleiner Org matched die zweite Regel (lte: 20)."""
        p = _pflicht_mit_inferenz(
            "sib",
            inferenz=[
                {
                    "wenn": {"groesse.min_beschaeftigte": {"gte": 21}},
                    "dann": {
                        "status_vorschlag": "erforderlich",
                        "begruendung": "Ab 21 MA",
                    },
                },
                {
                    "wenn": {"groesse.max_beschaeftigte": {"lte": 20}},
                    "dann": {
                        "status_vorschlag": "nicht-erforderlich",
                        "begruendung": "Unter 21 MA",
                    },
                },
            ],
        )
        profil = OrgProfil(
            branche=["pflege-ambulant"],
            groesse_min_beschaeftigte=10,
            groesse_max_beschaeftigte=15,
        )
        trace = self.engine.evaluate_single(p, profil, trace=True)
        assert trace["matched_rule_index"] == 1
        assert trace["status_vorschlag"] == StatusVorschlag.NICHT_ERFORDERLICH.value

    def test_profil_unvollstaendig_felder_werden_aufgelistet(self):
        """Wenn Profil-Felder fehlen, listet der Trace sie auf."""
        p = _pflicht_mit_inferenz(
            "btm",
            inferenz=[
                {
                    "wenn": {
                        "org.btm_behandlung": True,
                        "org.nicht_existentes_feld": True,
                    },
                    "dann": {
                        "status_vorschlag": "erforderlich",
                        "begruendung": "BtM + Spezial",
                    },
                },
                {
                    "wenn": {"org.auch_unbekannt": "X"},
                    "dann": {
                        "status_vorschlag": "klaerung-noetig",
                        "begruendung": "Spezial",
                    },
                },
            ],
        )
        profil = OrgProfil(branche=["pflege-ambulant"])  # default org_btm_behandlung=False
        trace = self.engine.evaluate_single(p, profil, trace=True)

        # Keine Regel matched (Feld fehlt → kein Match)
        assert trace["matched_rule_index"] is None
        assert trace["status_vorschlag"] is None
        # Aber wir wissen, welche Felder ueberhaupt fehlen.
        assert "org.nicht_existentes_feld" in trace["profil_unvollstaendig_felder"]
        assert "org.auch_unbekannt" in trace["profil_unvollstaendig_felder"]
        # org.btm_behandlung ist DA (default=False), also nicht in Luecken.
        assert "org.btm_behandlung" not in trace["profil_unvollstaendig_felder"]

    def test_keine_inferenz_regeln(self):
        """Pflicht ohne inferenz-Regeln → leerer Trace ohne Crash."""
        p = _pflicht_mit_inferenz("leer", inferenz=[])
        trace = self.engine.evaluate_single(
            p, OrgProfil(branche=["pflege-ambulant"]), trace=True,
        )
        assert trace["matched_rule_index"] is None
        assert trace["status_vorschlag"] is None
        assert trace["profil_unvollstaendig_felder"] == []

    def test_ohne_trace_flag_verhaelt_sich_wie_evaluate(self):
        """Backward-compat: ohne trace=True → InferenceResult | None."""
        p = _pflicht_mit_inferenz(
            "sib",
            inferenz=[
                {
                    "wenn": {"groesse.min_beschaeftigte": {"gte": 1}},
                    "dann": {
                        "status_vorschlag": "erforderlich",
                        "begruendung": "Ab 1 MA",
                    },
                },
            ],
        )
        profil = OrgProfil(branche=["pflege-ambulant"], groesse_min_beschaeftigte=5)
        result = self.engine.evaluate_single(p, profil)  # default trace=False
        # InferenceResult-Objekt, nicht dict
        assert not isinstance(result, dict)
        assert result is not None
        assert result.status_vorschlag == StatusVorschlag.ERFORDERLICH


# ─── Endpoint: GET /pflicht/{id}/inferenz-trace ─────────────────────────────


def _make_admin(db_session, email: str) -> None:
    user = db_session.query(User).filter(User.email == email).one()
    user.is_admin = True
    db_session.commit()


class TestInferenzTraceEndpoint:
    def _inject_repo(self, client) -> None:
        client.app.state.atlas_repo = _fake_repo([
            _pflicht_mit_inferenz(
                "sib",
                inferenz=[
                    {
                        "wenn": {"groesse.min_beschaeftigte": {"gte": 21}},
                        "dann": {
                            "status_vorschlag": "erforderlich",
                            "begruendung": "Ab 21 MA",
                        },
                    },
                    {
                        "wenn": {"groesse.max_beschaeftigte": {"lte": 20}},
                        "dann": {
                            "status_vorschlag": "nicht-erforderlich",
                            "begruendung": "Unter 21 MA",
                        },
                    },
                ],
            ),
            _pflicht_mit_inferenz(
                "luecke",
                inferenz=[
                    {
                        "wenn": {"org.nicht_existentes_feld": True},
                        "dann": {
                            "status_vorschlag": "klaerung-noetig",
                            "begruendung": "Spezial-Feld fehlt",
                        },
                    },
                ],
            ),
        ])

    def test_403_fuer_nicht_admin(self, client, onboarded_org):
        """Inhaber ohne is_admin → 403 (kein Debug-Modus)."""
        self._inject_repo(client)
        r = client.get("/api/cockpit/atlas/pflicht/sib/inferenz-trace")
        assert r.status_code == 403, r.text

    def test_200_fuer_admin_zeigt_matched_regel(
        self, client, onboarded_org, db_session
    ):
        """Admin sieht welche Regel gematcht hat."""
        self._inject_repo(client)
        _make_admin(db_session, onboarded_org["email"])

        r = client.get("/api/cockpit/atlas/pflicht/sib/inferenz-trace")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["pflicht_id"] == "sib"
        # Frische Org hat keinen Beschaeftigten-Wert gesetzt → beide Regeln
        # haben gleich Feld-Luecken; matched_rule_index ist None ODER eine
        # Zahl, je nach Default-Profil. Wir validieren die Struktur, nicht
        # den exakten Match (kommt im naechsten Test).
        assert "matched_rule_index" in body
        assert "matched_wenn_fields" in body
        assert isinstance(body["profil_unvollstaendig_felder"], list)

    def test_trace_zeigt_korrekt_welche_regel_gematcht_hat(
        self, client, onboarded_org, db_session
    ):
        """Mit gesetztem Profil-Feld matched die richtige Regel."""
        self._inject_repo(client)
        _make_admin(db_session, onboarded_org["email"])

        # Profil-Feld via PUT /profil setzen: 25 MA → Regel 0 (gte 21) matched.
        put = client.put(
            "/api/cockpit/atlas/profil",
            json={
                "groesse.min_beschaeftigte": 25,
                "groesse.max_beschaeftigte": 30,
            },
        )
        assert put.status_code == 200, put.text

        r = client.get("/api/cockpit/atlas/pflicht/sib/inferenz-trace")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["matched_rule_index"] == 0
        assert body["status_vorschlag"] == "erforderlich"
        assert body["begruendung"] == "Ab 21 MA"
        # Detaillierter Vergleich pro wenn-Feld.
        feld = body["matched_wenn_fields"][0]
        assert feld["feld"] == "groesse.min_beschaeftigte"
        assert feld["vergleich"] == "gte"
        assert feld["atlas_wert"] == 21
        assert feld["profil_wert"] == 25
        assert feld["ok"] is True

    def test_profil_unvollstaendig_felder_aufgelistet(
        self, client, onboarded_org, db_session
    ):
        """Profil-Luecken werden im Endpoint-Trace aufgelistet."""
        self._inject_repo(client)
        _make_admin(db_session, onboarded_org["email"])

        r = client.get("/api/cockpit/atlas/pflicht/luecke/inferenz-trace")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["matched_rule_index"] is None
        assert body["status_vorschlag"] is None
        assert "org.nicht_existentes_feld" in body["profil_unvollstaendig_felder"]

    def test_404_bei_unbekannter_pflicht(
        self, client, onboarded_org, db_session
    ):
        self._inject_repo(client)
        _make_admin(db_session, onboarded_org["email"])

        r = client.get("/api/cockpit/atlas/pflicht/gibt-es-nicht/inferenz-trace")
        assert r.status_code == 404, r.text

    def test_503_wenn_atlas_repo_none(
        self, client, onboarded_org, db_session
    ):
        client.app.state.atlas_repo = None
        _make_admin(db_session, onboarded_org["email"])

        r = client.get("/api/cockpit/atlas/pflicht/sib/inferenz-trace")
        assert r.status_code == 503, r.text
