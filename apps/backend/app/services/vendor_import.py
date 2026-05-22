"""Import von Org-Stammdaten aus Bestandssystem-Exporten (Phase 4, Stufe a/b).

Liest CSV-Exporte gängiger ambulanter Pflegesoftware (snap, MEDIFOX DAN,
Vivendi, myneva …) und mappt Spalten auf QPR-Org-Stammdatenfelder. Reine
Funktionen — kein DB-/HTTP-Zugriff. Das Mapping ist heuristisch (Spaltenname →
Org-Feld) mit einem generischen Default-Profil; vendor-spezifische Profile
können ergänzt werden, sobald echte Exportformate vorliegen.

DSGVO: bewusst NUR Org-/Betriebsstammdaten — KEINE Patienten-/Gesundheitsdaten.
"""

from __future__ import annotations

import csv
import io
import re

# Reihenfolge = Priorität (erstes Keyword-Match gewinnt je Spalte).
# (Keyword-Tupel in normalisierter Form, Org-Feld)
_GENERIC_RULES: list[tuple[tuple[str, ...], str]] = [
    (("iknummer", "iknr", "ik"), "ik_number"),
    (("ustidnr", "ustid", "umsatzsteuer"), "ust_id"),
    (("handelsregister", "registernr", "hrb", "register"), "register_no"),
    (("rechtsform",), "rechtsform"),
    (("rechtlichername", "legalname", "firmenname", "firma"), "legal_name"),
    (("namedesdienstes", "einrichtungsname", "einrichtung", "dienstname", "name"), "name"),
    (("strassehausnummer", "strasse", "anschriftstrasse", "adresse"), "street"),
    (("plz", "postleitzahl"), "postal_code"),
    (("ortstadt", "ort", "stadt"), "city"),
    (("rechnungsemail", "billingemail"), "billing_email"),
    (("rechnungsadresse", "billingaddress"), "billing_address"),
    (("kontaktemail", "email", "mail"), "contact_email"),
    (("mobilleitung", "leitungmobil", "mobil", "handy"), "leitung_mobil"),
    (("telefon", "tel", "telefonnummer"), "phone"),
    (("websitewebseite", "website", "webseite", "internet", "homepage"), "website"),
    (("trager", "traeger", "trägername"), "traeger_name"),
    (("geschaftsfuhrung", "geschaftsfuhrer", "geschäftsführung", "gf"), "manager_name"),
    (("stellvertretendeleitung", "stellvleitung", "stellvertretung"), "stellv_leitung_name"),
    (("pflegedienstleitung", "betreuungsleitung", "pdl", "leitung"), "leitung_name"),
    (("qualifikationleitung", "leitungqualifikation"), "leitung_qualifikation"),
    (("datenschutzbeauftragter", "dsbname", "dsb"), "dsb_name"),
    (("dsbkontakt", "datenschutzkontakt"), "dsb_contact"),
    (("qualitatsbeauftragter", "qmbeauftragter", "qmb"), "qmb_name"),
    (("hygienebeauftragter", "hygiene"), "hygiene_beauftragter"),
    (("versorgungsgebiet", "einzugsgebiet"), "versorgungsgebiet"),
    (("leistungsspektrum", "leistungsangebot", "leistungen"), "leistungsspektrum"),
    (("pflegesoftware", "software", "doku system", "dokusystem"), "pflegesoftware"),
]

# Vendor → Regelset. Bis echte Exportformate vorliegen nutzen alle das generische
# Profil; die Keys dokumentieren die unterstützten Systeme (org.pflegesoftware).
VENDOR_PROFILES: dict[str, list[tuple[tuple[str, ...], str]]] = {
    "generic": _GENERIC_RULES,
    "snap": _GENERIC_RULES,
    "medifox": _GENERIC_RULES,
    "dan": _GENERIC_RULES,
    "vivendi": _GENERIC_RULES,
    "myneva": _GENERIC_RULES,
}


def _norm(s: str) -> str:
    """Normalisiert einen Spaltennamen: lower, Umlaute, nur a-z0-9."""
    s = (s or "").strip().lower()
    s = (s.replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss"))
    return re.sub(r"[^a-z0-9]", "", s)


def _match_field(col: str, rules) -> str | None:
    n = _norm(col)
    if not n:
        return None
    for keywords, field in rules:
        if any(k in n for k in keywords):
            return field
    return None


def _read_pairs(content: str) -> list[tuple[str, str]]:
    """Liefert (Spaltenname, Wert)-Paare — unterstützt zwei Layouts:
    (1) Key-Value: zwei Spalten je Zeile (Feld; Wert).
    (2) Header + eine Datenzeile: Spaltenköpfe + erste Datenzeile.
    Delimiter (; oder ,) wird per Sniffer erkannt.
    """
    text = content.lstrip("﻿")  # BOM entfernen
    sample = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
        delim = dialect.delimiter
    except csv.Error:
        delim = ";" if sample.count(";") >= sample.count(",") else ","

    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    if not rows:
        return []

    # Key-Value-Layout: die meisten Zeilen haben genau 2 Spalten
    two_col = sum(1 for r in rows if len(r) == 2)
    if two_col >= max(2, len(rows) - 1):
        return [(r[0], r[1]) for r in rows if len(r) == 2]

    # Header + erste Datenzeile
    header = rows[0]
    data = rows[1] if len(rows) > 1 else [""] * len(header)
    return [(header[i], data[i] if i < len(data) else "") for i in range(len(header))]


def parse_org_csv(content: str, vendor: str | None = None) -> dict:
    """Mappt einen CSV-Export auf Org-Stammdatenfelder.

    Returns:
        {
          "vendor": "generic",
          "mapped": {feld: wert, ...},     # erkannte, nicht-leere Felder
          "unmapped": [{"column": str, "value": str}, ...],
        }
    """
    rules = VENDOR_PROFILES.get((vendor or "generic").lower(), _GENERIC_RULES)
    pairs = _read_pairs(content)
    mapped: dict[str, str] = {}
    unmapped: list[dict] = []
    for col, val in pairs:
        value = (val or "").strip()
        field = _match_field(col, rules)
        if field and value and field not in mapped:
            mapped[field] = value
        elif not field and value:
            unmapped.append({"column": col.strip(), "value": value})
    return {"vendor": (vendor or "generic").lower(), "mapped": mapped, "unmapped": unmapped}
