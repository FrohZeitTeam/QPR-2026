"""Regression-Tests aus dem Persona-Testlauf:
- 1b-Generator filtert ärztliche (QB3) Vorlagen aus
- Readiness-Status muss zum Bewertungstyp des Prüfpunkts passen
"""

from app.services import document_generator as dg
from app.services import doc_requirements as dr
from app.services import mappe_slots
from seed.seed_checklists import seed_from_files


def test_1b_slots_exclude_fem_and_clinical():
    keys_1a = {s.slot_key for s in mappe_slots.slots_for_pruefteil("1a")}
    keys_1b = {s.slot_key for s in mappe_slots.slots_for_pruefteil("1b")}
    # FEM + ärztliche/klinische QB3-Slots nur 1a
    assert "qb4.fem_dokumentation" in keys_1a
    assert "qb4.fem_dokumentation" not in keys_1b
    assert "qb3.medikamentenplan" not in keys_1b


def test_generator_replaces_unreleased_draft(client, onboarded_org):
    # Zweimal dieselbe Vorlage generieren → nur EIN aktiver Entwurf (ersetzt,
    # statt beliebig viele zu stapeln).
    r1 = client.post("/api/generator/generate", json={"template_id": "hygieneplan"})
    assert r1.status_code == 201, r1.text
    r2 = client.post("/api/generator/generate", json={"template_id": "hygieneplan"})
    assert r2.status_code == 201, r2.text
    docs = client.get("/api/documents").json()
    hyg = [d for d in docs if d.get("generator_template_id") == "hygieneplan"]
    assert len(hyg) == 1
    assert hyg[0]["id"] == r2.json()["id"]


def test_assessment_public_token_routing(client, db_session, onboarded_org):
    seed_from_files(db_session)
    created = client.post("/api/readiness/assessments", json={}).json()
    token = created["public_token"]
    assert token and len(token) >= 16 and not token.isdigit()

    # Zugriff per Token funktioniert und liefert dasselbe Assessment
    by_token = client.get(f"/api/readiness/assessments/{token}")
    assert by_token.status_code == 200, by_token.text
    assert by_token.json()["id"] == created["id"]

    # Rückwärtskompatibel: numerische id funktioniert weiterhin
    assert client.get(f"/api/readiness/assessments/{created['id']}").status_code == 200

    # Erfundenes Token → 404 (keine Existenz-/Datenpreisgabe)
    assert client.get("/api/readiness/assessments/deadbeefdeadbeefdeadbeefdeadbeef").status_code == 404
    # Fremde/nicht existierende numerische id → 404 (tenant-gebunden)
    assert client.get("/api/readiness/assessments/999999").status_code == 404


def test_requirements_pruefteil_aware():
    # Risikoassessment: 1a klinisch (Braden/NRS), 1b ohne diese
    r1a = " ".join(c["text"] for c in dr.requirements_for_slot("qb1.risikoassessment", "1a"))
    r1b = " ".join(c["text"] for c in dr.requirements_for_slot("qb1.risikoassessment", "1b"))
    assert "Braden" in r1a and "Braden" not in r1b
    assert "Destabilisierung" in r1b
    # Leistungsvertrag: HKP §37 nur 1a, §36 SGB XI nur 1b
    v1a = " ".join(c["text"] for c in dr.requirements_for_slot("qb2.leistungsvertrag", "1a"))
    v1b = " ".join(c["text"] for c in dr.requirements_for_slot("qb2.leistungsvertrag", "1b"))
    assert "§ 37 SGB V" in v1a and "§ 37 SGB V" not in v1b
    assert "§ 36 SGB XI" in v1b
    # Ohne Prüfteil (Audit-Sicht) sind beide enthalten
    vall = " ".join(c["text"] for c in dr.requirements_for_slot("qb2.leistungsvertrag"))
    assert "§ 37 SGB V" in vall and "§ 36 SGB XI" in vall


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
