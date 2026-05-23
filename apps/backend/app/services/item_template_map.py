"""Mapping: Readiness-Frage (item_code) → passende Generator-Vorlagen.

Kern des QM-Konzepts „Jede Frage ist durch uns lösbar"
(docs/konzept/qm-frage-entwurf-mapping.md, Prinzip 1): An einer Frage sollen NUR
die Vorlagen erscheinen, die genau diese Frage lösen — nicht der gesamte
QB-Vorrat. Ist ein item_code hier nicht hinterlegt, fällt das Frontend auf den
bisherigen QB-Filter (qb_key) zurück.

Pflege: nur EXISTIERENDE Template-IDs (aus document_generator.REGISTRY) eintragen.
Quelle der Zuordnung: docs/konzept/qm-audit/. Wird schrittweise je QB ergänzt.
"""

from __future__ import annotations

# item_code → Liste von Template-IDs (Reihenfolge = Anzeige-Priorität).
ITEM_TEMPLATE_MAP: dict[str, list[str]] = {
    # ── Teil 1a · QB5 (einrichtungsbezogen: QM, Hygiene, Personal/Leitung) ──
    "QB5.1.1": ["qm_handbuch", "verfahrensanweisung_sop"],
    # QB5.1.2 (Expertenstandards/Leitlinien) folgt mit leitlinien_nutzungsnachweis
    "QB5.1.3": ["massnahmen_evaluierungsbogen", "qm_handbuch"],
    "QB5.1.4": ["massnahmen_evaluierungsbogen", "verfahrensanweisung_sop"],
    "QB5.1.5": ["einarbeitungskonzept", "fortbildungsplan"],
    "QB5.2.1": ["hygieneplan", "desinfektionsplan"],
    "QB5.2.2": ["hygieneplan"],
    "QB5.2.3": ["desinfektionsplan"],
    "QB5.2.4": ["hygieneplan"],
    "QB5.3.1": ["stellenbeschreibung", "qualifikationsmatrix", "organigramm"],
    "QB5.3.2": ["stellenbeschreibung"],
    "QB5.3.3": ["organigramm", "stellenbeschreibung"],
    "QB5.3.4": ["dienst_tourenplan", "organigramm", "stellenbeschreibung"],
    "QB5.3.5": ["massnahmen_evaluierungsbogen", "verfahrensanweisung_sop"],
    "QB5.3.6": ["dienst_tourenplan", "qualifikationsmatrix"],
}


def template_ids_for_item(item_code: str | None) -> list[str] | None:
    """Vorlagen-IDs für eine Frage, oder None wenn kein explizites Mapping
    existiert (Aufrufer fällt dann auf den QB-Filter zurück)."""
    if not item_code:
        return None
    return ITEM_TEMPLATE_MAP.get(item_code)
