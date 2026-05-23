"""Leitlinien-/Expertenstandard-Bibliothek (QM-Konzept Prinzip 4).

Kuratierte, fachlich relevante Grundlagen, die der Dienst an den passenden
Readiness-Fragen ansehen, verlinken und in die Mappe übernehmen kann. Aus „nutzen
Sie X?" wird „hier ist X — in Mappe übernehmen".

Urheberrecht: DNQP-Expertenstandards sind kostenpflichtig → wir liefern Titel,
Jahr, Bestell-/Infolink und einen QPR-eigenen Kurzüberblick, NICHT den Volltext.
KRINKO/RKI- und AWMF-Inhalte sind frei verlinkbar.
"""

from __future__ import annotations

from typing import Any

# category: "expertenstandard" | "hygiene" | "leitlinie" | "recht"
LIBRARY_RESOURCES: list[dict[str, Any]] = [
    # ── DNQP-Expertenstandards (§ 113a SGB XI) ──
    {"id": "dnqp_dekubitus", "title": "Expertenstandard Dekubitusprophylaxe", "category": "expertenstandard", "year": "2017 (akt. 2022)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_sturz", "title": "Expertenstandard Sturzprophylaxe", "category": "expertenstandard", "year": "2013 (akt. 2022)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_schmerz_akut", "title": "Expertenstandard Schmerzmanagement (akute Schmerzen)", "category": "expertenstandard", "year": "2011 (akt. 2020)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_schmerz_chronisch", "title": "Expertenstandard Schmerzmanagement (chronische Schmerzen)", "category": "expertenstandard", "year": "2015 (akt. 2020)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_ernaehrung", "title": "Expertenstandard Ernährungsmanagement", "category": "expertenstandard", "year": "2010 (akt. 2017)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_kontinenz", "title": "Expertenstandard Kontinenzförderung", "category": "expertenstandard", "year": "2007 (akt. 2014)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_wunden", "title": "Expertenstandard Pflege von Menschen mit chronischen Wunden", "category": "expertenstandard", "year": "2015 (akt. 2024)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_entlassung", "title": "Expertenstandard Entlassungsmanagement", "category": "expertenstandard", "year": "2009 (akt. 2019)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    {"id": "dnqp_demenz", "title": "Expertenstandard Beziehungsgestaltung bei Menschen mit Demenz", "category": "expertenstandard", "year": "2018 (akt. 2024)", "source": "DNQP", "url": "https://www.dnqp.de/expertenstandards-und-auditinstrumente/", "license": "kostenpflichtig — Bestellung über DNQP"},
    # ── Hygiene (KRINKO/RKI, frei) ──
    {"id": "krinko_haendehygiene", "title": "KRINKO: Händehygiene in Einrichtungen des Gesundheitswesens", "category": "hygiene", "year": "2016", "source": "RKI/KRINKO", "url": "https://www.rki.de/DE/Themen/Infektionskrankheiten/Praevention/Kommissionen/KRINKO/krinko-empfehlungen.html", "license": "frei verlinkbar"},
    {"id": "krinko_flaechen", "title": "KRINKO: Anforderungen an die Flächenreinigung und -desinfektion", "category": "hygiene", "year": "2022", "source": "RKI/KRINKO", "url": "https://www.rki.de/DE/Themen/Infektionskrankheiten/Praevention/Kommissionen/KRINKO/krinko-empfehlungen.html", "license": "frei verlinkbar"},
    {"id": "krinko_mrsa", "title": "KRINKO: Empfehlungen zu MRSA in medizinischen und pflegerischen Einrichtungen", "category": "hygiene", "year": "2014", "source": "RKI/KRINKO", "url": "https://www.rki.de/DE/Themen/Infektionskrankheiten/Praevention/Kommissionen/KRINKO/krinko-empfehlungen.html", "license": "frei verlinkbar"},
    # ── Recht / Rahmen ──
    {"id": "rahmen_132a", "title": "Rahmenempfehlungen zur häuslichen Krankenpflege (§ 132a SGB V)", "category": "recht", "year": "aktuell", "source": "GKV-Spitzenverband", "url": "https://www.gkv-spitzenverband.de/", "license": "frei verlinkbar"},
]

_BY_ID = {r["id"]: r for r in LIBRARY_RESOURCES}

_ALL_DNQP = [r["id"] for r in LIBRARY_RESOURCES if r["category"] == "expertenstandard"]
_KRINKO = [r["id"] for r in LIBRARY_RESOURCES if r["category"] == "hygiene"]

# Welche Ressourcen sind an welcher Frage relevant? — prüfteil-getrennt
# (item_codes kollidieren über Prüfteile).
_LIBRARY_ITEM_MAP_1A: dict[str, list[str]] = {
    "QB5.1.2": _ALL_DNQP,                 # Expertenstandards/Leitlinien genutzt?
    "QB5.2.2": _KRINKO,                   # KRINKO-Konformität Hygiene
    "QB5.3.5": _ALL_DNQP,                 # Pflegeprozesse fachgerecht
}
_LIBRARY_ITEM_MAP_1B: dict[str, list[str]] = {
    "QB1.2.1": ["dnqp_sturz", "dnqp_demenz"],   # Risiken/Gefahren (Betreuung)
    "QB1.3.1": ["dnqp_demenz"],                  # Destabilisierung (oft Demenz)
    "QB3.2.2": _KRINKO,                          # Hygiene-Konformität
}

# Frontend-Referenz (Union); das Backend entscheidet prüfteil-genau.
LIBRARY_ITEMS_ALL = set(_LIBRARY_ITEM_MAP_1A) | set(_LIBRARY_ITEM_MAP_1B)


def resources_for_item(item_code: str | None, pruefteil: str | None = None) -> list[dict[str, Any]]:
    """Relevante Bibliotheks-Ressourcen für eine Frage (leer, wenn keine)."""
    if not item_code:
        return []
    table = _LIBRARY_ITEM_MAP_1B if pruefteil == "1b" else _LIBRARY_ITEM_MAP_1A
    ids = table.get(item_code, [])
    return [_BY_ID[i] for i in ids if i in _BY_ID]
