"""Follow-up-Tests aus dem Cross-Modell-Review (Issues #247+#248).

Reviewer-Befunde abgedeckt:
- Idempotenz: 2x POST /inferenz-run hintereinander schreibt KEINE redundante History
- History-Diff-Check: unveränderter Status → kein neuer History-Eintrag
- _bundesland_from_plz: Edge-Cases (leer/4-stellig/nicht-numerisch)
"""
from __future__ import annotations

import pytest

from app.models.organization import Organization
from app.models.user import User
from app.models.org_pflicht_status import OrgPflichtStatusHistory
from app.repositories import org_pflicht_status_repository as repo
from app.services.org_profil_builder import _bundesland_from_plz


def _ids(db, onboarded_org):
    user = db.query(User).filter(User.email == onboarded_org["email"]).one()
    org = db.query(Organization).first()
    return org.id, user.id


class TestHistoryDiffCheck:
    def test_unveraenderter_status_keine_neue_history(self, db_session, onboarded_org):
        """Reviewer-Befund: wiederholte Inferenz mit identischem Status sollte
        keine History-Bloat verursachen."""
        org_id, _ = _ids(db_session, onboarded_org)

        # Initial-Upsert (history += 1: alt=None → erforderlich)
        repo.upsert(db_session, org_id=org_id, pflicht_id="diff-test",
                    status="erforderlich", status_quelle="inferenz")
        db_session.commit()

        n_before = db_session.query(OrgPflichtStatusHistory).filter(
            OrgPflichtStatusHistory.org_id == org_id,
            OrgPflichtStatusHistory.pflicht_id == "diff-test",
        ).count()
        assert n_before == 1

        # Re-Upsert mit IDENTISCHEN Werten — soll KEINE neue History erzeugen
        for _ in range(5):
            repo.upsert(db_session, org_id=org_id, pflicht_id="diff-test",
                        status="erforderlich", status_quelle="inferenz")
        db_session.commit()

        n_after = db_session.query(OrgPflichtStatusHistory).filter(
            OrgPflichtStatusHistory.org_id == org_id,
            OrgPflichtStatusHistory.pflicht_id == "diff-test",
        ).count()
        assert n_after == 1, "History sollte unverändert sein bei identischem Status"

    def test_status_wechsel_erzeugt_history(self, db_session, onboarded_org):
        """Gegenstück: echter Wechsel → echter History-Eintrag."""
        org_id, _ = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="wechsel-test",
                    status="erforderlich", status_quelle="inferenz")
        db_session.commit()
        repo.upsert(db_session, org_id=org_id, pflicht_id="wechsel-test",
                    status="erfuellt", status_quelle="manuell")
        db_session.commit()

        n = db_session.query(OrgPflichtStatusHistory).filter(
            OrgPflichtStatusHistory.org_id == org_id,
            OrgPflichtStatusHistory.pflicht_id == "wechsel-test",
        ).count()
        assert n == 2, "Statuswechsel sollte exakt einen neuen History-Eintrag erzeugen"

    def test_quellen_wechsel_erzeugt_history(self, db_session, onboarded_org):
        """Auch wenn nur die Quelle wechselt (z.B. von inferenz zu manuell-bestätigt),
        ist das Audit-relevant."""
        org_id, _ = _ids(db_session, onboarded_org)
        repo.upsert(db_session, org_id=org_id, pflicht_id="quellen-test",
                    status="erfuellt", status_quelle="inferenz")
        db_session.commit()
        repo.upsert(db_session, org_id=org_id, pflicht_id="quellen-test",
                    status="erfuellt", status_quelle="manuell")  # gleicher Status, andere Quelle
        db_session.commit()
        n = db_session.query(OrgPflichtStatusHistory).filter(
            OrgPflichtStatusHistory.org_id == org_id,
            OrgPflichtStatusHistory.pflicht_id == "quellen-test",
        ).count()
        assert n == 2


class TestInferenzRunIdempotenz:
    def test_zweiter_run_keine_neuen_history_eintraege(self, client, db_session, onboarded_org):
        """Reviewer: 2x POST /inferenz-run sollte nicht zu doppelter History führen."""
        org_id, _ = _ids(db_session, onboarded_org)

        r1 = client.post("/api/cockpit/atlas/inferenz-run")
        assert r1.status_code == 200
        n1 = db_session.query(OrgPflichtStatusHistory).filter(
            OrgPflichtStatusHistory.org_id == org_id,
        ).count()

        r2 = client.post("/api/cockpit/atlas/inferenz-run")
        assert r2.status_code == 200
        n2 = db_session.query(OrgPflichtStatusHistory).filter(
            OrgPflichtStatusHistory.org_id == org_id,
        ).count()

        # Erster Run: viele History-Einträge (alle initial)
        # Zweiter Run: 0 neue (identische Vorschläge, History-Diff-Check greift)
        assert n2 == n1, f"Idempotenz verletzt: zweiter Run erzeugte {n2 - n1} History-Einträge"


class TestPlzBundeslandEdgeCases:
    @pytest.mark.parametrize("plz,expected", [
        ("10115", ["BE"]),           # Berlin Mitte
        ("80331", ["BY"]),           # München
        ("50667", ["NW"]),           # Köln
        ("01067", ["SN"]),           # Dresden
        ("28195", ["HB"]),           # Bremen
        ("20095", ["HH"]),           # Hamburg
        ("66111", ["SL"]),           # Saarbrücken
        ("21339", ["HH"]),           # Lüneburg — Heuristik-Grenzfall: 21xx ist mehrheitlich HH
                                      # (213-219 wäre NI, aber 2-stellig kann das nicht auflösen,
                                      # bekannte Heuristik-Schwäche dokumentiert in METHODE-Verweis)
        ("88045", ["BW"]),           # Friedrichshafen — wichtiger Test gegen alten "8→BY"-Bug
        ("", []),
        ("   ", []),
        (None, []),
        ("AB123", []),                # fremdes Format (nicht-Ziffer-Start) → keine Map
        ("1", []),                    # zu kurz (1-stellig)
        ("12", ["BE"]),               # nur 2 Stellen — reicht
    ])
    def test_plz_mapping(self, plz, expected):
        assert _bundesland_from_plz(plz) == expected
