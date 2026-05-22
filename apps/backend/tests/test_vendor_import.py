"""Tests Phase 4: Bestandssystem-Import (CSV-Stammdaten-Mapping)."""

import io

from app.services import vendor_import


# ── Reine Parser-Logik ──────────────────────────────────────────────────────

def test_parse_key_value_csv():
    csv_text = (
        "Feld;Wert\n"
        "Name des Dienstes;Sonnenschein Pflege GmbH\n"
        "IK-Nummer;123456789\n"
        "Straße;Musterweg 1\n"
        "PLZ;12345\n"
        "Ort;Musterstadt\n"
        "Pflegedienstleitung;Anna Klein\n"
        "Datenschutzbeauftragter;Extern GmbH\n"
        "Pflegesoftware;MediFox\n"
        "Lieblingsfarbe;Blau\n"
    )
    res = vendor_import.parse_org_csv(csv_text, vendor="snap")
    m = res["mapped"]
    assert m["name"] == "Sonnenschein Pflege GmbH"
    assert m["ik_number"] == "123456789"
    assert m["street"] == "Musterweg 1"
    assert m["postal_code"] == "12345"
    assert m["city"] == "Musterstadt"
    assert m["leitung_name"] == "Anna Klein"
    assert m["dsb_name"] == "Extern GmbH"
    assert m["pflegesoftware"] == "MediFox"
    # unbekannte Spalte landet in unmapped
    assert any(u["column"] == "Lieblingsfarbe" for u in res["unmapped"])


def test_parse_header_row_csv_comma():
    csv_text = (
        "Einrichtung,IK,Telefon,Ort\n"
        "Pflege Nord,987654321,030 111,Berlin\n"
    )
    res = vendor_import.parse_org_csv(csv_text)
    m = res["mapped"]
    assert m["name"] == "Pflege Nord"
    assert m["ik_number"] == "987654321"
    assert m["phone"] == "030 111"
    assert m["city"] == "Berlin"


def test_empty_values_ignored():
    res = vendor_import.parse_org_csv("Feld;Wert\nIK-Nummer;\nOrt;Köln\n")
    assert "ik_number" not in res["mapped"]
    assert res["mapped"]["city"] == "Köln"


# ── API ─────────────────────────────────────────────────────────────────────

def _csv_upload(client, text, *, vendor=None, apply=False):
    data = {"apply": str(apply).lower()}
    if vendor:
        data["vendor"] = vendor
    return client.post(
        "/api/org/import/stammdaten",
        files={"file": ("export.csv", io.BytesIO(text.encode("utf-8")), "text/csv")},
        data=data,
    )


def test_import_preview_does_not_apply(client, onboarded_org):
    r = _csv_upload(client, "Feld;Wert\nIK-Nummer;111222333\nOrt;Hamburg\n")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["applied"] is False
    assert body["mapped"]["ik_number"] == "111222333"
    # Org wurde NICHT verändert
    org = client.get("/api/org").json()
    assert org["ik_number"] != "111222333"


def test_import_apply_updates_org(client, onboarded_org):
    r = _csv_upload(client, "Feld;Wert\nIK-Nummer;111222333\nOrt;Hamburg\nPflegesoftware;snap\n", apply=True)
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True
    org = client.get("/api/org").json()
    assert org["ik_number"] == "111222333"
    assert org["city"] == "Hamburg"
    assert org["pflegesoftware"] == "snap"


def test_csv_now_allowed_as_document_upload(client, onboarded_org):
    r = client.post(
        "/api/documents",
        files={"file": ("liste.csv", io.BytesIO(b"a;b\n1;2\n"), "text/csv")},
        data={"title": "Fortbildungsliste", "doc_type": "fortbildungsnachweis", "qb_key": "QB5"},
    )
    assert r.status_code == 201, r.text
