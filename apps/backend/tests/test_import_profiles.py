"""Tests Issue #229 — Vendor-spezifische Import-Profile (Medifox/Vivendi/snap).

Für jeden Vendor existiert eine Sample-CSV in tests/fixtures/ im Format des
jeweiligen Herstellers (Encoding/Delimiter/Layout). Die Tests stellen sicher,
dass die Spalten echte QPR-Org-Felder treffen — keine reine Heuristik mehr.
"""

from __future__ import annotations

import io
from pathlib import Path

from app.services import vendor_import

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str, encoding: str) -> str:
    return (FIXTURES / name).read_bytes().decode(encoding)


# ── Profile-Definitionen ─────────────────────────────────────────────────────

def test_profiles_registered_for_all_vendors():
    """Alle versprochenen Vendoren haben ein dediziertes Profil."""
    for vendor in ("medifox", "vivendi", "snap", "generic"):
        prof = vendor_import.get_profile(vendor)
        assert prof.name, f"Profil für {vendor} fehlt"

    # Vendor-Profile haben Spalten-Mappings (außer generisch/myneva).
    assert vendor_import.get_profile("medifox").spalten_mapping
    assert vendor_import.get_profile("vivendi").spalten_mapping
    assert vendor_import.get_profile("snap").spalten_mapping

    # MEDIFOX-Default-Encoding ist CP1252 (Issue #229).
    assert vendor_import.get_profile("medifox").encoding == "cp1252"
    # snap nutzt UTF-8 mit BOM.
    assert vendor_import.get_profile("snap").encoding == "utf-8-sig"
    # snap- und Medifox-Delimiter sind Semikolon.
    assert vendor_import.get_profile("snap").delimiter == ";"
    assert vendor_import.get_profile("medifox").delimiter == ";"


def test_dan_alias_routes_to_medifox():
    """'dan' ist ein Alias für MEDIFOX DAN."""
    assert vendor_import.get_profile("dan").name == vendor_import.get_profile("medifox").name


def test_list_profiles_for_ui():
    """list_profiles() liefert UI-taugliche Beschreibungen je Vendor."""
    profiles = vendor_import.list_profiles()
    keys = {p["key"] for p in profiles}
    # Aliase werden dedupliziert (dan -> medifox), daher mind. 5 Profile.
    assert {"generic", "medifox", "vivendi", "snap", "myneva"}.issubset(keys)
    for p in profiles:
        assert p["beispieldatei"] or p["key"] == "generic"
        assert "encoding" in p and "delimiter" in p


# ── MEDIFOX DAN ──────────────────────────────────────────────────────────────

def test_medifox_fixture_maps_expected_fields():
    text = _load("medifox_einrichtung.csv", "cp1252")
    res = vendor_import.parse_org_csv(text, vendor="medifox")
    m = res["mapped"]
    assert res["profile"] == "MEDIFOX DAN"
    assert m["name"] == "Pflegedienst Sonnenschein"
    assert m["legal_name"] == "Sonnenschein Pflegedienst GmbH"
    assert m["traeger_name"] == "Sonnenschein Holding"
    assert m["rechtsform"] == "GmbH"
    assert m["ik_number"] == "461234567"
    assert m["ust_id"] == "DE123456789"
    assert m["street"] == "Hauptstraße 12"
    assert m["postal_code"] == "30159"
    assert m["city"] == "Hannover"
    assert m["phone"] == "0511 1234567"
    assert m["contact_email"] == "kontakt@sonnenschein.de"
    assert m["website"] == "www.sonnenschein.de"
    assert m["manager_name"] == "Karin Sonne"
    assert m["leitung_name"] == "Anna Müller"
    assert m["stellv_leitung_name"] == "Bernd Klein"
    assert m["leitung_qualifikation"] == "Pflegefachfrau (B.Sc.)"
    assert m["dsb_name"] == "DSB-Service Nord GmbH"
    assert m["dsb_contact"] == "dsb@nord-service.de"
    assert m["qmb_name"] == "Tanja Quark"
    assert m["hygiene_beauftragter"] == "Heiko Hieger"
    assert m["versorgungsgebiet"] == "Region Hannover"
    assert "SGB V" in m["leistungsspektrum"]


# ── Vivendi ──────────────────────────────────────────────────────────────────

def test_vivendi_fixture_maps_expected_fields():
    text = _load("vivendi_mandant.csv", "utf-8")
    res = vendor_import.parse_org_csv(text, vendor="vivendi")
    m = res["mapped"]
    assert res["profile"].startswith("Vivendi")
    assert m["name"] == "Ambulanter Pflegedienst Vivendi-Nord"
    assert m["legal_name"] == "Vivendi-Nord Pflegedienst GmbH"
    assert m["traeger_name"] == "Vivendi-Nord Träger e.V."
    assert m["rechtsform"] == "GmbH"
    assert m["ik_number"] == "460987654"
    assert m["ust_id"] == "DE987654321"
    assert m["street"] == "Lindenallee 5"
    assert m["postal_code"] == "22301"
    assert m["city"] == "Hamburg"
    assert m["phone"] == "040 7654321"
    assert m["contact_email"] == "info@vivendi-nord.de"
    assert m["website"] == "www.vivendi-nord.de"
    assert m["manager_name"] == "Petra Lind"
    assert m["leitung_name"] == "Sabine Stark"
    assert m["stellv_leitung_name"] == "Mario Klein"
    assert m["leitung_qualifikation"] == "Pflegefachmann"
    assert m["dsb_name"] == "Datenschutz Nord GmbH"
    assert m["dsb_contact"] == "dsb@datenschutz-nord.de"
    assert m["qmb_name"] == "Olaf Quark"
    assert m["hygiene_beauftragter"] == "Heike Hieger"
    assert m["versorgungsgebiet"] == "Hamburg-Nord"
    assert "SGB V" in m["leistungsspektrum"]


# ── snap (Hephaistos) ────────────────────────────────────────────────────────

def test_snap_fixture_maps_expected_fields():
    # UTF-8 with BOM — die Service-Schicht entfernt das BOM beim Parsen.
    text = _load("snap_stammdaten.csv", "utf-8-sig")
    res = vendor_import.parse_org_csv(text, vendor="snap")
    m = res["mapped"]
    assert res["profile"].startswith("snap")
    assert m["name"] == "snap-Pflegeservice Berlin"
    assert m["legal_name"] == "snap-Pflegeservice Berlin GmbH"
    assert m["traeger_name"] == "Berliner Pflegegruppe"
    assert m["rechtsform"] == "GmbH"
    assert m["ik_number"] == "460112233"
    assert m["ust_id"] == "DE112233445"
    assert m["register_no"] == "HRB 99887"
    assert m["street"] == "Friedrichstraße 100"
    assert m["postal_code"] == "10117"
    assert m["city"] == "Berlin"
    assert m["phone"] == "030 1112233"
    assert m["leitung_mobil"] == "0171 9988776"
    assert m["contact_email"] == "kontakt@snap-berlin.de"
    assert m["website"] == "www.snap-berlin.de"
    assert m["manager_name"] == "Hans Berlin"
    assert m["leitung_name"] == "Iris Eis"
    assert m["stellv_leitung_name"] == "Tom Tau"
    assert m["leitung_qualifikation"] == "Pflegefachfrau (B.A.)"
    assert m["dsb_name"] == "dsb-extern Berlin GmbH"
    assert m["dsb_contact"] == "dsb@dsb-extern.berlin"
    assert m["qmb_name"] == "Olga QM"
    assert m["hygiene_beauftragter"] == "Holger Hygiene"
    assert m["versorgungsgebiet"] == "Berlin-Mitte"
    assert m["pflegesoftware"] == "snap"


# ── Vendor-Mapping schlägt Heuristik ─────────────────────────────────────────

def test_explicit_mapping_beats_generic_heuristic():
    """Wenn ein Vendor-Mapping einen Spaltennamen explizit kennt, wird es
    bevorzugt — auch wenn die generische Heuristik etwas anderes raten würde.
    """
    # MEDIFOX kennt "Bezeichnung" als 'name'. Generische Heuristik würde
    # "Bezeichnung" nicht treffen. (3+ Spalten verhindert Key/Value-Layout.)
    csv_text = "Bezeichnung;PLZ;Ort\nMustereinrichtung;12345;Musterstadt\n"
    res = vendor_import.parse_org_csv(csv_text, vendor="medifox")
    assert res["mapped"]["name"] == "Mustereinrichtung"
    assert res["mapped"]["postal_code"] == "12345"
    assert res["mapped"]["city"] == "Musterstadt"


def test_generic_fallback_still_works_for_vendor():
    """Unbekannte Spalten werden vom Vendor-Profil per Heuristik gefangen."""
    # 'Lieblingsfarbe' ist in keinem Profil — landet in unmapped.
    csv_text = "Feld;Wert\nIK-Nummer;111\nLieblingsfarbe;Grün\n"
    res = vendor_import.parse_org_csv(csv_text, vendor="medifox")
    assert res["mapped"]["ik_number"] == "111"
    assert any(u["column"] == "Lieblingsfarbe" for u in res["unmapped"])


# ── API: /api/org/import/profiles ────────────────────────────────────────────

def test_api_lists_import_profiles(client, onboarded_org):
    r = client.get("/api/org/import/profiles")
    assert r.status_code == 200, r.text
    body = r.json()
    assert "profiles" in body
    keys = {p["key"] for p in body["profiles"]}
    assert {"medifox", "vivendi", "snap", "generic"}.issubset(keys)


def test_api_import_medifox_cp1252(client, onboarded_org):
    """End-to-End: MEDIFOX-CP1252-Datei wird mit vendor=medifox korrekt
    dekodiert und gemappt (Issue #229: Encoding-Auswahl aus Profil)."""
    raw = (FIXTURES / "medifox_einrichtung.csv").read_bytes()
    r = client.post(
        "/api/org/import/stammdaten",
        files={"file": ("einrichtung.csv", io.BytesIO(raw), "text/csv")},
        data={"vendor": "medifox", "apply": "false"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mapped"]["ik_number"] == "461234567"
    assert body["mapped"]["street"] == "Hauptstraße 12"
    assert body["mapped"]["leitung_name"] == "Anna Müller"
    assert body["applied"] is False
