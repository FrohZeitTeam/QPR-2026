"""Tests Projekt P3 — Fall-/Plausibilitäts-Modul (R2).

Zwei Ebenen:
  1. Reine Check-/Invarianten-Tests (kein DB) — §6.2 + die fünf Falsch-grün-
     Invarianten §6.3.
  2. Integration über die API — tenant-scoped, Cross-Tenant-404, Pseudonym-
     Validierung, Befund-Neuberechnung beim Glied-Update.
"""

from __future__ import annotations

import pytest

from app.services import case_plausibility_service as svc
from app.services.case_plausibility_service import (
    AspectChain,
    Glied,
    compute_straenge,
    run_checks,
)


# ══════════════════════════════════════════════════════════════════════════════
# Reine Check-Tests (§6.2)
# ══════════════════════════════════════════════════════════════════════════════


def _chain(qb, ac, **glieder):
    """Baut eine AspectChain aus glied=signal kwargs (oder glied=Glied)."""
    gl = []
    for name, val in glieder.items():
        if isinstance(val, Glied):
            gl.append(val)
        else:
            gl.append(Glied(glied_intern=name, signal=val))
    return AspectChain(qb_key=qb, aspect_code=ac, glieder=gl)


def test_bedarf_ohne_plan_loest_aus():
    chain = _chain("QB2", "QB2.1", bedarf="stark", planung="offen")
    findings = run_checks(chain)
    codes = {f.regel_code for f in findings}
    assert svc.BEDARF_OHNE_PLAN in codes
    f = next(f for f in findings if f.regel_code == svc.BEDARF_OHNE_PLAN)
    assert f.schwere == "risiko"
    assert f.begruendung  # lesbare Begründung


def test_plan_ohne_durchfuehrung_loest_aus():
    chain = _chain("QB2", "QB2.1", planung="stark", durchfuehrung="offen")
    assert any(f.regel_code == svc.PLAN_OHNE_DURCHFUEHRUNG for f in run_checks(chain))


def test_massnahme_ohne_wirkung_loest_aus():
    chain = _chain("QB2", "QB2.1", durchfuehrung="stark", wirksamkeit="offen")
    f = [x for x in run_checks(chain) if x.regel_code == svc.MASSNAHME_OHNE_WIRKUNG]
    assert f and f[0].schwere == "risiko"


def test_ereignis_ohne_reaktion_ist_schwer():
    # Event verknüpft, keine belegte Reaktion + Nachsteuerung offen → D-Verdacht.
    bedarf = Glied(glied_intern="bedarf", signal="stark", has_event=True,
                   event_reaktion_belegt=False)
    chain = AspectChain(qb_key="QB2", aspect_code="QB2.1",
                        glieder=[bedarf, Glied("nachsteuerung", "offen")])
    f = [x for x in run_checks(chain) if x.regel_code == svc.EREIGNIS_OHNE_REAKTION]
    assert f and f[0].schwere == "schwer"


def test_negative_folge_ist_schwer():
    g = Glied(glied_intern="wirksamkeit", signal="teil", negative_folgen=True)
    chain = AspectChain(qb_key="QB1", aspect_code="QB1.2", glieder=[g])
    f = [x for x in run_checks(chain) if x.regel_code == svc.NEGATIVE_FOLGE_EINGETRETEN]
    assert f and f[0].schwere == "schwer"


def test_kette_nur_doku_ist_info_hinweis():
    glieder = [
        Glied("bedarf", "stark"),
        Glied("planung", "stark"),
        Glied("durchfuehrung", "stark"),
        Glied("wirksamkeit", "stark", nur_doku=True),
        Glied("nachsteuerung", "stark"),
    ]
    chain = AspectChain(qb_key="QB2", aspect_code="QB2.1", glieder=glieder)
    f = [x for x in run_checks(chain) if x.regel_code == svc.KETTE_NUR_DOKU]
    assert f and f[0].schwere == "hinweis" and f[0].signal_strang == "info"


def test_vollstaendige_kette_keine_befunde():
    glieder = [Glied(g, "stark") for g in svc.GLIED_INTERN]
    chain = AspectChain(qb_key="QB2", aspect_code="QB2.1", glieder=glieder)
    assert run_checks(chain) == []


def test_glied_mapping_extern():
    assert svc.glied_extern("durchfuehrung") == "massnahme"
    assert svc.glied_extern("wirksamkeit") == "ergebnis"
    assert svc.glied_extern("nachsteuerung") == "ergebnis"
    assert svc.glied_extern("bedarf") == "bedarf"


# ══════════════════════════════════════════════════════════════════════════════
# Falsch-grün-Invarianten (§6.3) — verbindlich, je als Test fixiert
# ══════════════════════════════════════════════════════════════════════════════


def test_invariante_1_unbeantwortet_nie_gruen():
    """(1) Ein leeres/offenes Glied ist offen, nie grün → Ampel nicht grün."""
    glieder = [Glied("bedarf", "stark"), Glied("planung", "offen")]
    chain = AspectChain("QB2", "QB2.1", glieder)
    straenge = compute_straenge([chain], run_checks(chain), "1a")
    assert straenge["ergebnisqualitaet"].ampel != "gruen"


def test_invariante_2_doku_ohne_wirkung_nie_gruen():
    """(2) Maßnahme dokumentiert, Wirksamkeit offen → nicht grün."""
    glieder = [
        Glied("bedarf", "stark"), Glied("planung", "stark"),
        Glied("durchfuehrung", "stark"), Glied("wirksamkeit", "offen"),
    ]
    chain = AspectChain("QB2", "QB2.1", glieder)
    straenge = compute_straenge([chain], run_checks(chain), "1a")
    assert straenge["ergebnisqualitaet"].ampel == "rot"


def test_invariante_3_severe_deckelt_hart_auf_rot():
    """(3) Ein schwer/D-Befund setzt die Ergebnis-Ampel hart auf rot."""
    glieder = [
        Glied("bedarf", "stark"), Glied("planung", "stark"),
        Glied("durchfuehrung", "stark"),
        Glied("wirksamkeit", "stark", negative_folgen=True),  # D
        Glied("nachsteuerung", "stark"),
    ]
    chain = AspectChain("QB2", "QB2.1", glieder)
    findings = run_checks(chain)
    assert any(f.schwere == "schwer" for f in findings)
    straenge = compute_straenge([chain], findings, "1a")
    assert straenge["ergebnisqualitaet"].ampel == "rot"


def test_invariante_4_strang_isolation():
    """(4) Ein offener Schutz-Punkt (QB4) ändert die Ergebnis-Ampel NICHT."""
    erg = AspectChain("QB2", "QB2.1", [Glied(g, "stark") for g in svc.GLIED_INTERN])
    schutz = AspectChain(
        "QB4", "QB4.1",
        [Glied("bedarf", "offen", signal_strang="schutz")],
    )
    straenge = compute_straenge([erg, schutz], run_checks(erg) + run_checks(schutz), "1a")
    # Ergebnis-Ampel darf durch den offenen Schutz-Punkt nicht rot werden.
    assert straenge["ergebnisqualitaet"].ampel != "rot"
    # Schutz-Strang ist beschreibend (grau), nie eine Note.
    assert straenge["schutz"].ampel == "grau"


def test_invariante_4_gruener_strang_rettet_roten_nicht():
    """(4) Ein grüner Schutz-Strang rettet einen roten Ergebnis-Strang nicht."""
    erg = AspectChain("QB1", "QB1.1", [Glied("bedarf", "offen")])
    schutz = AspectChain("QB4", "QB4.1", [Glied("bedarf", "stark", signal_strang="schutz")])
    straenge = compute_straenge([erg, schutz], run_checks(erg), "1a")
    assert straenge["ergebnisqualitaet"].ampel == "rot"


def test_invariante_5_vertretbar_aendert_ampel_nicht():
    """(5) Die vertretbar-Quittung deckt nicht zu — die Ampel-Berechnung kennt sie
    gar nicht (sie ist nur ein Vermerk auf dem persistierten Befund)."""
    glieder = [Glied("bedarf", "stark"), Glied("planung", "offen")]
    chain = AspectChain("QB2", "QB2.1", glieder)
    before = compute_straenge([chain], run_checks(chain), "1a")["ergebnisqualitaet"].ampel
    # compute_straenge nimmt kein vertretbar-Argument → unverändert.
    after = compute_straenge([chain], run_checks(chain), "1a")["ergebnisqualitaet"].ampel
    assert before == after != "gruen"


def test_qb5_nicht_auf_fall_ebene():
    """QB5 (1a) gehört nicht auf die Fall-Ebene — kein Strang."""
    assert svc.strang_for_qb("QB5", "1a") is None
    assert svc.strang_for_qb("QB3", "1b") is None


def test_fachabnahme_gate_kein_gruen_ohne_abnahme():
    """Solange FACHABNAHME_AKTIV False: keine grüne Ergebnis-Ampel (falsch-gelb)."""
    glieder = [Glied(g, "stark") for g in ("bedarf", "planung", "durchfuehrung",
                                           "wirksamkeit", "nachsteuerung")]
    chain = AspectChain("QB2", "QB2.1", glieder)
    straenge = compute_straenge([chain], run_checks(chain), "1a")
    assert svc.FACHABNAHME_AKTIV is False
    assert straenge["ergebnisqualitaet"].ampel != "gruen"


def test_stichprobe_vorschlag_diversitaet():
    cases = [
        {"token": "t1", "mobilitaet": "mobil", "kognition": "unauffaellig", "hkp_aufwand": "keiner"},
        {"token": "t2", "mobilitaet": "mobil", "kognition": "unauffaellig", "hkp_aufwand": "keiner"},
        {"token": "t3", "mobilitaet": "immobil", "kognition": "schwer", "hkp_aufwand": "hoch"},
    ]
    chosen = svc.suggest_stichprobe(cases, ziel=2)
    # t1 (erstes seiner Kombi) und t3 (neue Kombi) bevorzugt vor t2 (Duplikat).
    assert chosen == ["t1", "t3"]


# ══════════════════════════════════════════════════════════════════════════════
# Integration über die API
# ══════════════════════════════════════════════════════════════════════════════


_VALID_CASE = {"person_ref": "Person 3", "mobilitaet": "eingeschr"}


def _create_case(client, payload=None) -> dict:
    resp = client.post("/api/cases", json=payload or _VALID_CASE)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_case_returns_201(client, onboarded_org):
    c = _create_case(client)
    assert c["person_ref"] == "Person 3"
    assert c["status"] == "aktiv"
    assert c["pruefteil"] == "1a"  # aus org default
    assert len(c["public_token"]) == 32


def test_create_case_rejects_klardaten(client, onboarded_org):
    resp = client.post("/api/cases", json={"person_ref": "Max Mustermann"})
    assert resp.status_code == 422


def test_create_case_rejects_geburtsdatum(client, onboarded_org):
    resp = client.post("/api/cases", json={"person_ref": "01.02.1940"})
    assert resp.status_code == 422


def test_list_and_filter_cases(client, onboarded_org):
    _create_case(client)
    _create_case(client, {"person_ref": "Person 7", "mobilitaet": "mobil"})
    resp = client.get("/api/cases?mobilitaet=mobil")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["person_ref"] == "Person 7"


def test_set_chain_link_triggers_findings(client, onboarded_org):
    c = _create_case(client)
    tok = c["public_token"]
    # Bedarf stark setzen
    r1 = client.put(
        f"/api/cases/{tok}/chain/QB2.1/bedarf",
        json={"qb_key": "QB2", "signal": "stark"},
    )
    assert r1.status_code == 200, r1.text
    # Planung offen → Befund bedarf_ohne_plan
    r2 = client.put(
        f"/api/cases/{tok}/chain/QB2.1/planung",
        json={"qb_key": "QB2", "signal": "offen"},
    )
    assert r2.status_code == 200, r2.text
    detail = r2.json()
    codes = {f["regel_code"] for f in detail["findings"]}
    assert svc.BEDARF_OHNE_PLAN in codes
    assert detail["straenge"]["ergebnisqualitaet"]["ampel"] != "gruen"


def test_get_detail_404_for_unknown(client, onboarded_org):
    resp = client.get("/api/cases/doesnotexist")
    assert resp.status_code == 404


def test_cross_tenant_is_404(client, onboarded_org, second_org_client):
    c = _create_case(client)
    tok = c["public_token"]
    # Zweite Org darf den Fall nicht sehen → 404 (nicht 403).
    resp = second_org_client.get(f"/api/cases/{tok}")
    assert resp.status_code == 404


def test_vertretbar_does_not_change_ampel(client, onboarded_org):
    c = _create_case(client)
    tok = c["public_token"]
    client.put(f"/api/cases/{tok}/chain/QB2.1/bedarf",
               json={"qb_key": "QB2", "signal": "stark"})
    r = client.put(f"/api/cases/{tok}/chain/QB2.1/planung",
                   json={"qb_key": "QB2", "signal": "offen"})
    detail = r.json()
    ampel_before = detail["straenge"]["ergebnisqualitaet"]["ampel"]
    finding_id = detail["findings"][0]["id"]
    rq = client.post(f"/api/cases/{tok}/findings/{finding_id}/vertretbar",
                     json={"vertretbar": True})
    assert rq.status_code == 200
    after = client.get(f"/api/cases/{tok}").json()
    assert after["straenge"]["ergebnisqualitaet"]["ampel"] == ampel_before
    # Quittung ist vermerkt, deckt aber nicht zu.
    assert after["findings"][0]["vertretbar"] is True
    assert after["findings"][0]["schwere"] == "risiko"


def test_p8_schnittstelle_liefert_pseudonym(client, onboarded_org):
    c = _create_case(client)
    tok = c["public_token"]
    client.put(f"/api/cases/{tok}/chain/QB2.1/durchfuehrung",
               json={"qb_key": "QB2", "signal": "stark", "item_code": "QB2.1.2"})
    client.put(f"/api/cases/{tok}/chain/QB2.1/wirksamkeit",
               json={"qb_key": "QB2", "signal": "offen"})
    resp = client.get("/api/cases/plausibilitaet?qb_key=QB2")
    assert resp.status_code == 200
    befunde = resp.json()
    assert befunde
    b = befunde[0]
    assert b["fall_id"] == "Person 3"  # Pseudonym, keine PII
    assert b["kettenglied"] in ("bedarf", "planung", "massnahme", "ergebnis")
    assert b["plausibilitaets_befund"] in svc.PLAUSIBILITAETS_BEFUND


def test_stichprobe_vorschlag_endpoint(client, onboarded_org):
    _create_case(client)
    _create_case(client, {"person_ref": "Person 7", "mobilitaet": "mobil"})
    resp = client.get("/api/cases/stichprobe/vorschlag?ziel=9")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["vorschlag"]) == 2
    assert "schwaechste_glieder" in data
