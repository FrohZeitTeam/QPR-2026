"""Mapping: Readiness-Frage (item_code) → passende Generator-Vorlagen.

Kern des QM-Konzepts „Jede Frage ist durch uns lösbar"
(docs/konzept/qm-frage-entwurf-mapping.md, Prinzip 1): An einer Frage erscheinen
NUR die Vorlagen, die genau diese Frage lösen — nicht der gesamte QB-Vorrat.

WICHTIG: item_codes sind NICHT prüfteil-übergreifend eindeutig (z. B. „QB3.1.1"
ist in 1a eine ärztliche HKP-Frage, in 1b eine QM-Frage; QB1/QB2 existieren in
beiden Prüfteilen mit unterschiedlicher Bedeutung). Deshalb getrennte Maps je
Prüfteil. Ist ein item_code nicht hinterlegt, fällt das Backend/Frontend auf den
QB-Filter (qb_key) zurück.

Nur EXISTIERENDE Template-IDs eintragen. Quelle: docs/konzept/qm-audit/mapping-*.md.
Items mit „LÜCKE" (kein passendes Template) bekommen die nächstbeste Näherung,
bis die neue Vorlage gebaut ist.
"""

from __future__ import annotations

# ── Teil 1a ──────────────────────────────────────────────────────────────────
_MAP_1A: dict[str, list[str]] = {
    # QB1 — unabhängig von vereinbarten Leistungen
    "QB1.1.1": ["pflegeanamnese", "aufnahmebogen", "pflegeplanung"],
    "QB1.1.2": ["pflegeanamnese", "pflegeplanung"],
    "QB1.1.3": ["aufnahmebogen", "stammblatt"],
    "QB1.2.1": ["risikoassessment_bogen"],
    "QB1.2.2": ["pflegeplanung"],
    "QB1.2.3": ["beratungsprotokoll_risiken"],
    "QB1.2.4": ["beratungsprotokoll_risiken"],
    "QB1.3.1": ["sturzprotokoll"],
    "QB1.3.2": ["beratungsprotokoll_risiken"],
    # QB2 — Versorgung im Rahmen vereinbarter Leistungen
    "QB2.1.1": ["risikoassessment_bogen", "pflegeanamnese"],
    "QB2.1.2": ["pflegeplanung", "leistungsnachweis"],
    "QB2.1.3": ["risikoassessment_bogen", "beratungsprotokoll_risiken"],
    "QB2.2.1": ["pflegeanamnese", "pflegeplanung"],
    "QB2.2.2": ["pflegeplanung"],
    "QB2.2.3": ["angehoerigen_kommunikationsprotokoll"],
    "QB2.3.1": ["pflegeanamnese", "pflegeplanung"],
    "QB2.3.2": ["pflegeplanung"],
    "QB2.3.3": ["angehoerigen_kommunikationsprotokoll"],
    "QB2.4.1": ["pflegeanamnese", "pflegeplanung"],
    "QB2.4.2": ["pflegeplanung"],
    "QB2.4.3": ["angehoerigen_kommunikationsprotokoll"],
    "QB2.4.4": ["pflegeplanung"],
    "QB2.5.1": ["leistungsnachweis"],
    "QB2.5.2": ["pflegeanamnese", "leistungsnachweis"],
    "QB2.5.3": ["hautbefund_verlaufsbogen", "leistungsnachweis"],
    "QB2.6.1": ["pflegeanamnese", "risikoassessment_bogen"],
    "QB2.6.2": ["pflegeplanung", "leistungsnachweis"],
    "QB2.6.3": ["leistungsnachweis"],
    "QB2.7.1": ["pflegeanamnese", "risikoassessment_bogen"],
    "QB2.7.2": ["pflegeplanung", "leistungsnachweis"],
    "QB2.7.3": ["leistungsnachweis", "beratungsprotokoll_risiken"],
    "QB2.8.1": ["pflegeanamnese"],
    "QB2.8.2": ["pflegeplanung"],
    "QB2.8.3": ["pflegeplanung", "leistungsnachweis"],
    "QB2.9.1": ["pflegeanamnese", "angehoerigen_kommunikationsprotokoll"],
    "QB2.9.2": ["anleitungsplan_angehoerige"],
    "QB2.9.3": ["anleitungsplan_angehoerige", "angehoerigen_kommunikationsprotokoll"],
    "QB2.9.4": ["anleitungsplan_angehoerige"],
    "QB2.10.1": ["pflegeanamnese"],
    "QB2.10.2": ["anleitungsplan_patient"],
    "QB2.10.3": ["anleitungsplan_patient", "leistungsnachweis"],
    "QB2.10.4": ["anleitungsplan_patient"],
    # QB3 — Maßnahmen ärztlich verordneter Leistungen (HKP/AKI/pHKP)
    "QB3.1.1": ["behandlungspflege_leistungsnachweis", "arzt_kommunikationsblatt"],
    "QB3.1.2": ["hkp_kommunikationslog", "arzt_kommunikationsblatt"],
    "QB3.1.3": ["dienst_tourenplan", "qualifikationsmatrix"],
    "QB3.1.4": ["leitlinien_checkliste_hkp", "verfahrensanweisung_sop", "fortbildungsnachweis_register"],
    "QB3.2.1": ["aki_aufnahmedokumentation", "arzt_kommunikationsblatt"],
    "QB3.2.2": ["aki_risikoplan", "notfallplan"],
    "QB3.2.3": ["vitalwertprotokoll", "behandlungspflege_leistungsnachweis", "arzt_kommunikationsblatt"],
    "QB3.2.4": ["hkp_kommunikationslog", "arzt_kommunikationsblatt"],
    "QB3.2.5": ["verfahrensanweisung_sop"],
    "QB3.2.6": ["verfahrensanweisung_sop", "fortbildungsnachweis_register", "qualifikationsmatrix"],
    "QB3.2.7": ["aki_angehoerigen_schulungsnachweis", "angehoerigen_kommunikationsprotokoll"],
    "QB3.2.8": ["pflegeplanung", "arzt_kommunikationsblatt"],
    "QB3.3.1": ["phkp_aufnahmedokumentation", "arzt_kommunikationsblatt"],
    "QB3.3.2": ["phkp_krisenplan", "risikoassessment_bogen"],
    "QB3.3.3": ["behandlungspflege_leistungsnachweis", "arzt_kommunikationsblatt"],
    "QB3.3.4": ["pflegeplanung", "arzt_kommunikationsblatt"],
    "QB3.3.5": ["angehoerigen_kommunikationsprotokoll"],
    "QB3.3.6": ["fallbesprechungsprotokoll_phkp", "arzt_kommunikationsblatt"],
    "QB3.3.7": ["qualifikationsmatrix", "fortbildungsnachweis_register"],
    # QB4 — Sonstige Qualitätsaspekte (Freitext/Beratung, kein Score)
    "QB4.1.1": ["angehoerigen_kommunikationsprotokoll"],
    "QB4.1.2": ["angehoerigen_kommunikationsprotokoll"],
    "QB4.1.3": ["angehoerigen_kommunikationsprotokoll", "beschwerdeformular"],
    "QB4.2.1": ["gewaltschutzkonzept", "meldeprotokoll_gewalt", "fortbildungsnachweis_register"],
    "QB4.2.2": ["meldeprotokoll_gewalt", "gewaltschutzkonzept"],
    "QB4.2.3": ["gewaltschutzkonzept", "fortbildungsnachweis_register"],
    # QB5 — einrichtungsbezogen (QM, Hygiene, Personal/Leitung)
    "QB5.1.1": ["qm_handbuch", "verfahrensanweisung_sop"],
    "QB5.1.2": ["leitlinien_nutzungsnachweis", "qm_handbuch"],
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

# ── Teil 1b (Betreuungsdienste) ───────────────────────────────────────────────
_MAP_1B: dict[str, list[str]] = {
    # QB1 — personenbezogen (A-D)
    "QB1.1.1": ["aufnahmebogen", "pflegeanamnese"],
    "QB1.1.2": ["pflegeanamnese", "aufnahmebogen"],
    "QB1.2.1": ["risikoassessment_bogen"],
    "QB1.2.2": ["pflegeplanung", "risikoassessment_bogen"],
    "QB1.2.3": ["betreuungsverlaufsdokumentation", "notfallplan"],
    "QB1.3.1": ["betreuungsverlaufsdokumentation", "notfallplan"],
    "QB1.3.2": ["angehoerigen_kommunikationsprotokoll"],
    "QB1.4.1": ["pflegeanamnese"],
    "QB1.4.2": ["betreuungsplanung_1b"],
    "QB1.4.3": ["betreuungsverlaufsdokumentation", "leistungsnachweis"],
    # QB2 — personenbezogen (Freitext, kein Score)
    "QB2.1.1": ["angehoerigen_kommunikationsprotokoll"],
    "QB2.1.2": ["angehoerigen_kommunikationsprotokoll", "leistungsvertrag"],
    "QB2.1.3": ["angehoerigen_kommunikationsprotokoll"],
    "QB2.2.1": ["gewaltschutzkonzept"],
    "QB2.2.2": ["meldeprotokoll_gewalt", "gewaltschutzkonzept"],
    "QB2.2.3": ["gewaltschutzkonzept"],
    # QB3 — einrichtungsbezogen (binär)
    "QB3.1.1": ["qm_handbuch", "verfahrensanweisung_sop"],
    "QB3.1.2": ["qm_handbuch", "massnahmen_evaluierungsbogen"],
    "QB3.1.3": ["qm_handbuch", "einarbeitungskonzept", "verfahrensanweisung_sop"],
    "QB3.1.4": ["qm_handbuch", "massnahmen_evaluierungsbogen"],
    "QB3.2.1": ["hygieneplan", "desinfektionsplan"],
    "QB3.2.2": ["hygieneplan"],
    "QB3.2.3": ["desinfektionsplan", "hygiene_begehungsprotokoll_1b"],
    "QB3.2.4": ["hygiene_begehungsprotokoll_1b", "hygieneplan"],
    "QB3.3.1": ["qualifizierungsnachweis_betreuungskraft", "qualifikationsmatrix"],
    "QB3.3.2": ["stellenbeschreibung"],
    "QB3.3.3": ["stellenbeschreibung"],
    "QB3.3.4": ["stellenbeschreibung", "organigramm"],
    "QB3.3.5": ["betreuungsplanung_1b", "qm_handbuch"],
}


def template_ids_for_item(item_code: str | None, pruefteil: str | None = None) -> list[str] | None:
    """Vorlagen-IDs für eine Frage, oder None wenn kein explizites Mapping
    existiert (Aufrufer fällt dann auf den QB-Filter zurück).

    pruefteil ("1a"/"1b") ist nötig, weil item_codes nicht prüfteil-übergreifend
    eindeutig sind. Ohne pruefteil wird 1a angenommen (Default-Markt).
    """
    if not item_code:
        return None
    table = _MAP_1B if pruefteil == "1b" else _MAP_1A
    return table.get(item_code)


def items_for_template(template_id: str, pruefteil: str | None = None) -> list[str]:
    """Umkehrung: alle item_codes, die auf diese Vorlage zeigen (für die Individualisierung:
    welche Bestandsaufnahme-Antworten gehören inhaltlich zu diesem Dokument)."""
    if not template_id:
        return []
    table = _MAP_1B if pruefteil == "1b" else _MAP_1A
    return [code for code, tpls in table.items() if template_id in (tpls or [])]
