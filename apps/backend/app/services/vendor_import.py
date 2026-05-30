"""Import von Org-Stammdaten aus Bestandssystem-Exporten (Phase 4, Stufe a/b).

Liest CSV-Exporte gängiger ambulanter Pflegesoftware (snap, MEDIFOX DAN,
Vivendi, myneva …) und mappt Spalten auf QPR-Org-Stammdatenfelder. Reine
Funktionen — kein DB-/HTTP-Zugriff.

Architektur (seit Issue #229):
    1. Vendor-spezifische ImportProfile mit echten Spaltennamen aus
       Stammdaten-Exporten (Best Effort: basiert auf öffentlich dokumentierten
       Exportformaten/Feldbezeichnern der Hersteller; bei Abweichungen greift
       die generische Heuristik als Fallback). Profile dokumentieren zusätzlich
       Encoding-, Delimiter- und Datumsformat-Default des jeweiligen Systems.
    2. Generisches Keyword-Profil als Fallback, falls eine Spalte nicht im
       expliziten Mapping erscheint (z. B. neuere Export-Version).

DSGVO: bewusst NUR Org-/Betriebsstammdaten — KEINE Patienten-/Gesundheitsdaten.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

# ── Generisches Heuristik-Profil ─────────────────────────────────────────────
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


@dataclass(frozen=True)
class ImportProfile:
    """Profil für einen Vendor-CSV-Export.

    Felder:
        name:            Anzeigename des Vendors (z. B. "MEDIFOX DAN").
        spalten_mapping: Quell-Spaltenname (genau wie im Export) → QPR-Feld.
                         Wird vor der generischen Heuristik geprüft (Vorrang).
        encoding:        Default-Encoding des Exports (CP1252, UTF-8, …).
        delimiter:       Standard-Trennzeichen (";" bei MEDIFOX/snap/Vivendi).
        date_format:     Datumsformat (für künftige Datumsfelder; aktuell nur
                         dokumentarisch — Org-Stammdaten enthalten keine Daten).
        beispieldatei:   Kurzbeschreibung, wie der Export im Quellsystem
                         erzeugt wird (für UI-Hinweis).
        erfahrungsbasiert: True wenn das Mapping auf öffentlich verfügbaren
                         Doku-Snippets / Erfahrungswerten beruht und nicht
                         vom Hersteller offiziell freigegeben ist.
        regeln:          Optionale zusätzliche Heuristik-Regeln (Tupel-Keyword
                         → Feld). Default: generische Regeln als Fallback.
    """

    name: str
    spalten_mapping: dict[str, str]
    encoding: str = "utf-8"
    delimiter: str = ";"
    date_format: str = "%d.%m.%Y"
    beispieldatei: str = ""
    erfahrungsbasiert: bool = True
    regeln: list[tuple[tuple[str, ...], str]] = field(default_factory=lambda: list(_GENERIC_RULES))


# ── Vendor-spezifische Profile ───────────────────────────────────────────────
#
# Hinweis (DSGVO/Disclaimer): Die Spaltennamen orientieren sich an öffentlich
# dokumentierten Stammdaten-/Einrichtungs-Exportformaten der jeweiligen
# Hersteller (Doku-Snippets, Webinare, Community-Foren). Hersteller-Exports
# können je nach Version/Modul abweichen — bei Treffer-Lücken übernimmt die
# generische Keyword-Heuristik. Profile sind als "erfahrungsbasiert" markiert.

# MEDIFOX DAN (ambulant) — CSV-Export "Einrichtungsstammdaten".
# Encoding: CP1252 (Windows-1252), Delimiter: ";", Datum: dd.mm.yyyy.
_MEDIFOX_PROFILE = ImportProfile(
    name="MEDIFOX DAN",
    encoding="cp1252",
    delimiter=";",
    date_format="%d.%m.%Y",
    beispieldatei=(
        "MEDIFOX DAN → Stammdaten → Einrichtung → 'Export' (CSV). "
        "Datei wird i. d. R. als 'Einrichtung.csv' (CP1252, Semikolon-getrennt) erzeugt."
    ),
    spalten_mapping={
        "Einrichtungsname": "name",
        "Bezeichnung": "name",
        "Rechtlicher Name": "legal_name",
        "Trägername": "traeger_name",
        "Träger": "traeger_name",
        "Rechtsform": "rechtsform",
        "IK-Nummer": "ik_number",
        "IK": "ik_number",
        "USt-IdNr.": "ust_id",
        "USt-IdNr": "ust_id",
        "Handelsregister": "register_no",
        "Straße": "street",
        "Strasse": "street",
        "Hausnummer": "street",  # bei Bedarf: nachträglich konkatenieren
        "PLZ": "postal_code",
        "Ort": "city",
        "Telefon": "phone",
        "Telefon-Zentrale": "phone",
        "E-Mail": "contact_email",
        "Email": "contact_email",
        "Web": "website",
        "Webseite": "website",
        "Geschäftsführung": "manager_name",
        "Pflegedienstleitung": "leitung_name",
        "PDL": "leitung_name",
        "Stellvertretende PDL": "stellv_leitung_name",
        "Qualifikation PDL": "leitung_qualifikation",
        "Datenschutzbeauftragter": "dsb_name",
        "DSB-Kontakt": "dsb_contact",
        "Qualitätsbeauftragter": "qmb_name",
        "Hygienebeauftragter": "hygiene_beauftragter",
        "Versorgungsgebiet": "versorgungsgebiet",
        "Leistungsangebot": "leistungsspektrum",
    },
)

# Vivendi (Connext) — Stammdaten-Export aus Mandanten-/Einrichtungsverwaltung.
# Encoding: UTF-8 (neuere Versionen) bzw. CP1252; Delimiter: ";".
_VIVENDI_PROFILE = ImportProfile(
    name="Vivendi (Connext)",
    encoding="utf-8",
    delimiter=";",
    date_format="%d.%m.%Y",
    beispieldatei=(
        "Vivendi → Mandant/Einrichtung → 'Stammdaten exportieren' (CSV). "
        "Üblich: UTF-8 mit Semikolon; ältere Vivendi-Versionen liefern CP1252."
    ),
    spalten_mapping={
        "EinrichtungName": "name",
        "MandantName": "name",
        "Bezeichnung": "name",
        "JuristischerName": "legal_name",
        "Träger": "traeger_name",
        "TraegerName": "traeger_name",
        "Rechtsform": "rechtsform",
        "IKNr": "ik_number",
        "IK-Nr": "ik_number",
        "UStIdNr": "ust_id",
        "Handelsregister": "register_no",
        "Strasse": "street",
        "Straße": "street",
        "PLZ": "postal_code",
        "Ort": "city",
        "Telefon": "phone",
        "Fax": "phone",  # Fallback – Fax ist kein eigenes Org-Feld
        "EMail": "contact_email",
        "E-Mail": "contact_email",
        "Internet": "website",
        "Geschaeftsfuehrung": "manager_name",
        "Geschäftsführung": "manager_name",
        "Leitung": "leitung_name",
        "PDL": "leitung_name",
        "StellvLeitung": "stellv_leitung_name",
        "QualifikationLeitung": "leitung_qualifikation",
        "DSB": "dsb_name",
        "DSBKontakt": "dsb_contact",
        "QMB": "qmb_name",
        "Hygiene": "hygiene_beauftragter",
        "Versorgungsregion": "versorgungsgebiet",
        "Leistungen": "leistungsspektrum",
    },
)

# snap (Hephaistos) — "Stammdaten-Export" der Einrichtung.
# Encoding: UTF-8 (mit BOM), Delimiter: ";".
_SNAP_PROFILE = ImportProfile(
    name="snap (Hephaistos)",
    encoding="utf-8-sig",
    delimiter=";",
    date_format="%d.%m.%Y",
    beispieldatei=(
        "snap → Einrichtung → 'Stammdaten exportieren' (CSV, UTF-8 mit BOM, "
        "Semikolon-getrennt). Häufig 2-spaltig (Feld;Wert)."
    ),
    spalten_mapping={
        "Name der Einrichtung": "name",
        "Einrichtung": "name",
        "Dienstname": "name",
        "Rechtlicher Name": "legal_name",
        "Firma": "legal_name",
        "Träger": "traeger_name",
        "Trägername": "traeger_name",
        "Rechtsform": "rechtsform",
        "IK-Nummer": "ik_number",
        "IKNr": "ik_number",
        "USt-IdNr": "ust_id",
        "Registernummer": "register_no",
        "Straße": "street",
        "Hausnummer": "street",
        "PLZ": "postal_code",
        "Ort": "city",
        "Telefon": "phone",
        "Mobil": "leitung_mobil",
        "E-Mail": "contact_email",
        "Webseite": "website",
        "Homepage": "website",
        "Geschäftsführung": "manager_name",
        "Pflegedienstleitung": "leitung_name",
        "PDL": "leitung_name",
        "Stellvertretung PDL": "stellv_leitung_name",
        "Qualifikation Leitung": "leitung_qualifikation",
        "Datenschutzbeauftragter": "dsb_name",
        "DSB-Kontakt": "dsb_contact",
        "Qualitätsbeauftragter": "qmb_name",
        "Hygienebeauftragter": "hygiene_beauftragter",
        "Versorgungsgebiet": "versorgungsgebiet",
        "Leistungsangebot": "leistungsspektrum",
        "Pflegesoftware": "pflegesoftware",
    },
)

# myneva — bislang nur generisches Heuristik-Profil (kein dokumentierter
# Standard-Export verfügbar; Mapping greift via Keyword-Heuristik).
_MYNEVA_PROFILE = ImportProfile(
    name="myneva",
    encoding="utf-8",
    delimiter=";",
    date_format="%d.%m.%Y",
    beispieldatei=(
        "myneva → Stammdaten-Export (CSV). Spaltenbezeichner variieren je "
        "Modul; fällt automatisch auf generische Heuristik zurück."
    ),
    spalten_mapping={},  # nur Heuristik
)

# Generisches Profil (Fallback).
_GENERIC_PROFILE = ImportProfile(
    name="Generisch (Heuristik)",
    encoding="utf-8",
    delimiter=";",
    date_format="%d.%m.%Y",
    beispieldatei=(
        "Beliebige CSV (UTF-8 oder CP1252, Komma/Semikolon/Tab). "
        "Spalten werden per Keyword-Heuristik auf Org-Felder gemappt."
    ),
    erfahrungsbasiert=False,  # bewusst kein Vendor-spezifisches Versprechen
    spalten_mapping={},
)


# Vendor → Profil. Aliase ("dan") werden auf das jeweilige Hauptprofil gemappt.
VENDOR_PROFILES: dict[str, ImportProfile] = {
    "generic": _GENERIC_PROFILE,
    "medifox": _MEDIFOX_PROFILE,
    "dan": _MEDIFOX_PROFILE,  # MEDIFOX DAN
    "vivendi": _VIVENDI_PROFILE,
    "snap": _SNAP_PROFILE,
    "myneva": _MYNEVA_PROFILE,
}


def get_profile(vendor: str | None) -> ImportProfile:
    """Liefert das ImportProfile für einen Vendor-Key (case-insensitive)."""
    return VENDOR_PROFILES.get((vendor or "generic").lower(), _GENERIC_PROFILE)


# ── Hilfsfunktionen ──────────────────────────────────────────────────────────

def _norm(s: str) -> str:
    """Normalisiert einen Spaltennamen: lower, Umlaute, nur a-z0-9."""
    s = (s or "").strip().lower()
    s = (s.replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss"))
    return re.sub(r"[^a-z0-9]", "", s)


def _build_explicit_lookup(mapping: dict[str, str]) -> dict[str, str]:
    """Baut ein normalisiertes Lookup aus dem expliziten Vendor-Mapping."""
    return {_norm(src): target for src, target in mapping.items() if src}


def _match_field(col: str, profile: ImportProfile, explicit_lookup: dict[str, str]) -> str | None:
    """Vendor-Mapping zuerst, dann generische Heuristik (Fallback)."""
    n = _norm(col)
    if not n:
        return None
    # 1) Explizites Vendor-Mapping (Vorrang).
    if n in explicit_lookup:
        return explicit_lookup[n]
    # 2) Generische Heuristik.
    for keywords, field_name in profile.regeln:
        if any(k in n for k in keywords):
            return field_name
    return None


def _read_pairs(content: str, preferred_delim: str | None = None) -> list[tuple[str, str]]:
    """Liefert (Spaltenname, Wert)-Paare — unterstützt zwei Layouts:
    (1) Key-Value: zwei Spalten je Zeile (Feld; Wert).
    (2) Header + eine Datenzeile: Spaltenköpfe + erste Datenzeile.

    Delimiter-Erkennung:
      * Falls preferred_delim (aus Vendor-Profil) im Sample vorkommt, hat er
        Vorrang — vermeidet Fehlerkennung bei nur einer Datenzeile.
      * Sonst csv.Sniffer; sonst Mehrheits-Heuristik.
    """
    text = content.lstrip("﻿")  # BOM entfernen
    sample = text[:2048]

    delim: str | None = None
    if preferred_delim and preferred_delim in sample:
        delim = preferred_delim
    if delim is None:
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


# ── Hauptfunktion ────────────────────────────────────────────────────────────

def parse_org_csv(content: str, vendor: str | None = None) -> dict:
    """Mappt einen CSV-Export auf Org-Stammdatenfelder.

    Wendet zuerst das explizite Vendor-Mapping an (Issue #229) und füllt
    fehlende Spalten per generischer Heuristik auf.

    Returns:
        {
          "vendor": "medifox",
          "profile": "MEDIFOX DAN",
          "mapped": {feld: wert, ...},     # erkannte, nicht-leere Felder
          "unmapped": [{"column": str, "value": str}, ...],
        }
    """
    profile = get_profile(vendor)
    explicit_lookup = _build_explicit_lookup(profile.spalten_mapping)
    pairs = _read_pairs(content, preferred_delim=profile.delimiter)

    mapped: dict[str, str] = {}
    unmapped: list[dict] = []
    for col, val in pairs:
        value = (val or "").strip()
        field_name = _match_field(col, profile, explicit_lookup)
        if field_name and value and field_name not in mapped:
            mapped[field_name] = value
        elif not field_name and value:
            unmapped.append({"column": col.strip(), "value": value})
    return {
        "vendor": (vendor or "generic").lower(),
        "profile": profile.name,
        "mapped": mapped,
        "unmapped": unmapped,
    }


def list_profiles() -> list[dict]:
    """Listet alle Vendor-Profile (für UI/Hint-Anzeige).

    Returns: [{key, name, encoding, delimiter, beispieldatei, ...}, ...]
    """
    seen: set[str] = set()
    out: list[dict] = []
    for key, prof in VENDOR_PROFILES.items():
        # Aliase (z. B. "dan") überspringen, sonst Duplikate.
        if prof.name in seen:
            continue
        seen.add(prof.name)
        out.append({
            "key": key,
            "name": prof.name,
            "encoding": prof.encoding,
            "delimiter": prof.delimiter,
            "date_format": prof.date_format,
            "beispieldatei": prof.beispieldatei,
            "erfahrungsbasiert": prof.erfahrungsbasiert,
            "spalten_anzahl": len(prof.spalten_mapping),
        })
    return out
