"""Regression-Tests aus dem Persona-Testlauf:
- 1b-Generator filtert ärztliche (QB3) Vorlagen aus
- Readiness-Status muss zum Bewertungstyp des Prüfpunkts passen
"""

from app.services import document_generator as dg
from seed.seed_checklists import seed_from_files


def test_list_templates_1b_excludes_qb3_aerztlich():
    ids_1a = {t.id for t in dg.list_templates("1a")}
    ids_1b = {t.id for t in dg.list_templates("1b")}
    # 1a hat ärztliche Behandlungspflege-Vorlagen (qb_key QB3)
    qb3 = {t.id for t in dg.REGISTRY if t.qb_key == "QB3"}
    assert qb3, "Erwartet QB3-Vorlagen im Registry"
    assert qb3 & ids_1a == qb3          # 1a sieht sie
    assert not (qb3 & ids_1b)           # 1b sieht KEINE davon
    # andere Vorlagen bleiben für 1b erhalten
    assert "hygieneplan" in ids_1b


def _catalog(client):
    r = client.get("/api/catalog/active")
    assert r.status_code == 200, r.text
    return r.json()


def _find_item(catalog, typ):
    for asp in catalog["aspects"]:
        if asp["bewertungstyp"] == typ and asp["items"]:
            return asp["items"][0]["id"]
    return None


def test_status_must_match_bewertungstyp(client, db_session, onboarded_org):
    seed_from_files(db_session)
    cat = _catalog(client)
    a = client.post("/api/readiness/assessments", json={}).json()
    aid = a["id"]

    abcd_item = _find_item(cat, "ABCD")
    binaer_item = _find_item(cat, "binaer")

    # ABCD-Item akzeptiert A, lehnt "ja" ab
    assert client.put(f"/api/readiness/assessments/{aid}/answers/{abcd_item}", json={"status": "A"}).status_code == 200
    r = client.put(f"/api/readiness/assessments/{aid}/answers/{abcd_item}", json={"status": "ja"})
    assert r.status_code == 422

    # binär-Item akzeptiert ja, lehnt "A" ab
    if binaer_item:
        assert client.put(f"/api/readiness/assessments/{aid}/answers/{binaer_item}", json={"status": "ja"}).status_code == 200
        r = client.put(f"/api/readiness/assessments/{aid}/answers/{binaer_item}", json={"status": "A"})
        assert r.status_code == 422
