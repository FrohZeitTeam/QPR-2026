"""Mappen-Soll-Slot-Modell (Phase 1).

Vereint Generator-Vorlagen (REGISTRY) und Praxisnachweise zu EINEM Katalog von
Pflicht-Slots der Prüfungsmappe. Jeder Slot ist befüllbar durch
  (a) einen generierten Entwurf (generator_template_id),
  (b) ein hochgeladenes eigenes Dokument,
  (c) einen laufenden Praxisnachweis (Upload aus dem Echtbetrieb).

Der Katalog ist eine In-Code-Konstante (keine DB-Tabelle in Phase 1). Der Status
je Slot wird rein funktional aus den zugeordneten Dokumenten berechnet
(testbar, ohne DB).

Entscheidungen (gelockt):
- `laeuft_ab` zählt als erfüllt.
- Jedes Template ist Generator GENAU EINES Slots (Default-Slot) — saubere
  Reverse-Map template_id -> slot_key für die Auto-Zuordnung beim Generieren.
- Bestands-Uploads gelten als freigegeben (released_at backfilled).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class SlotDef:
    slot_key: str
    qb_key: str
    title: str
    kind: str                       # "dokument" | "praxisnachweis"
    required_for: tuple[str, ...]   # Teilmenge von ("1a", "1b")
    generator_template_id: str | None = None
    accepts_doc_types: tuple[str, ...] = ()
    item_codes: tuple[str, ...] = ()
    expiry_relevant: bool = False


# ── Slot-Katalog ──────────────────────────────────────────────────────────────
# kind=dokument  → einmalige Grundlagendokumente (Konzepte/Pläne/Verträge)
# kind=praxisnachweis → laufende, fallbezogene Nachweise aus dem Echtbetrieb
_ALL = ("1a", "1b")
_ONLY_1A = ("1a",)
_ONLY_1B = ("1b",)

# Upload-Hinweise für Slots OHNE Generator-Vorlage (sonst nur „Hochladen" ohne
# Orientierung). Spezifische Hinweise je Slot, generischer Fallback nach kind.
_SLOT_UPLOAD_HINTS: dict[str, str] = {
    "qb5.hygiene_begehung": "Ausgefüllte Begehungs-/Kontrollprotokolle der Hygiene hochladen (mind. jährlich).",
    "qb4.schulung_gewaltpraevention": "Teilnahmenachweise/Schulungsbelege zur Gewaltprävention hochladen.",
    "qb5.audit_protokolle": "Protokolle interner Audits oder Qualitätszirkel hochladen.",
    "qb5.personalakten_quali": "Qualifikationsnachweise (Zeugnisse/Urkunden) aus den Personalakten hochladen.",
    "qb5.bestellung_leitung": "Bestellungsurkunde bzw. Arbeitsvertrag der verantwortlichen Leitung hochladen.",
    "qb5.bestellungen_beauftragte": "Bestellungsurkunden der Beauftragten hochladen — oder direkt im Team-Bereich über 'Funktion bestellen' erzeugen.",
    "qb5.vertretungsregelung": "Schriftliche Vertretungsregelung für Abwesenheiten der Leitung hochladen.",
    "qb3.aerztl_verordnungen": "Aktuelle ärztliche Verordnungen (extern, vom verordnenden Arzt) hochladen.",
    "qb5.fortbildungsnachweise": "Teilnehmerlisten/Zertifikate durchgeführter Fortbildungen hochladen.",
}


def _upload_hint(slot: SlotDef) -> str:
    """Hinweis, WAS hochzuladen ist — nur für Slots ohne Generator-Vorlage."""
    if slot.generator_template_id:
        return ""
    specific = _SLOT_UPLOAD_HINTS.get(slot.slot_key)
    if specific:
        return specific
    if slot.kind == "praxisnachweis":
        return "Laufenden Nachweis aus dem Echtbetrieb hochladen (z. B. ausgefüllte Protokolle/Listen)."
    return "Eigenes Dokument hochladen."


MAPPE_SLOTS: list[SlotDef] = [
    # ── QB1 — Allgemeine/risikobezogene Aspekte (1a + 1b) ───────────────────
    SlotDef("qb1.aufnahmebogen", "QB1", "Aufnahme-/Stammdatenbogen", "dokument", _ALL,
            "aufnahmebogen", ("sonstiges",), ("QB1.1.1",)),
    SlotDef("qb1.stammblatt", "QB1", "Stammblatt / Notfalldatenblatt", "dokument", _ALL,
            "stammblatt", ("sonstiges",), ("QB1.1.1",)),
    SlotDef("qb1.einwilligung", "QB1", "Einwilligung / Datenschutz (ausgefüllt)", "praxisnachweis", _ALL,
            "einwilligungsdokument", ("sonstiges",), ("QB1.1.4", "QB5.6.4"), expiry_relevant=True),
    SlotDef("qb1.anamnese", "QB1", "Pflege-/Betreuungsanamnese inkl. Biographie", "praxisnachweis", _ALL,
            "pflegeanamnese", ("sonstiges",), ("QB1.1.3", "QB1.4.1")),
    SlotDef("qb1.risikoassessment", "QB1", "Risikoassessments (Sturz/Dekubitus/Ernährung/Schmerz)", "praxisnachweis", _ALL,
            "risikoassessment_bogen", ("sonstiges",), ("QB1.2.1", "QB1.2.2", "QB1.2.3", "QB1.2.4")),
    SlotDef("qb1.sturzprotokoll", "QB1", "Sturz- und Ereignisprotokolle", "praxisnachweis", _ALL,
            "sturzprotokoll", ("sonstiges",), ("QB1.3.4",)),

    # ── QB2 — Individuell vereinbarte / Betreuungs-Leistungen ───────────────
    SlotDef("qb2.leistungsvertrag", "QB2", "Leistungs-/Pflegevertrag", "dokument", _ALL,
            "leistungsvertrag", ("pflegevertrag",), ("QB2.2.1",), expiry_relevant=True),
    SlotDef("qb2.leistungsnachweis", "QB2", "Tägliche Leistungsnachweise", "praxisnachweis", _ALL,
            "leistungsnachweis", ("sonstiges",), ("QB2.1.2", "QB2.2.1", "QB2.3.1")),
    # 1a: klinische Pflegeplanung im PESR-Schema. 1b nutzt stattdessen die
    # Betreuungsplanung (§ 36 SGB XI) — eigener Slot, damit betreuungsplanung_1b
    # nicht slotlos bleibt und pflegeplanung 1b nicht fälschlich angeboten wird (#28).
    SlotDef("qb2.pflegeplanung", "QB2", "Pflegeplanung (PESR)", "praxisnachweis", _ONLY_1A,
            "pflegeplanung", ("pflegekonzept",), ("QB1.4.2", "QB1.2.5"), expiry_relevant=True),
    SlotDef("qb1.betreuungsplanung", "QB1", "Betreuungsplanung (§ 36 SGB XI)", "praxisnachweis", _ONLY_1B,
            "betreuungsplanung_1b", ("pflegekonzept",), ("QB1.4.2", "QB1.4.1"), expiry_relevant=True),

    # ── QB3 — Ärztlich verordnete Maßnahmen (NUR 1a) ────────────────────────
    SlotDef("qb3.medikamentenplan", "QB3", "Medikamentenplan / -dokumentation", "praxisnachweis", _ONLY_1A,
            "medikamentenplan", ("sonstiges",), ("QB3.1.1", "QB3.1.2")),
    SlotDef("qb3.wunddokumentation", "QB3", "Wunddokumentation inkl. Verlauf", "praxisnachweis", _ONLY_1A,
            "wunddokumentation", ("sonstiges",), ("QB3.2.1", "QB3.2.2")),
    SlotDef("qb3.schmerzprotokoll", "QB3", "Schmerzprotokoll", "praxisnachweis", _ONLY_1A,
            "schmerzprotokoll", ("sonstiges",), ("QB3.3.1", "QB3.3.2", "QB3.3.3")),
    SlotDef("qb3.vitalwertprotokoll", "QB3", "Vitalwert- / Blutzuckerprotokoll", "praxisnachweis", _ONLY_1A,
            "vitalwertprotokoll", ("sonstiges",), ("QB3.6.1", "QB3.6.2")),
    SlotDef("qb3.behandlungspflege_nachweis", "QB3", "Behandlungspflege-Leistungsnachweis", "praxisnachweis", _ONLY_1A,
            "behandlungspflege_leistungsnachweis", ("sonstiges",), ("QB3.7.1", "QB3.4.2")),
    SlotDef("qb3.arztkommunikation", "QB3", "Arzt-Kommunikations- / Verordnungsblatt", "praxisnachweis", _ONLY_1A,
            "arzt_kommunikationsblatt", ("sonstiges",), ("QB3.7.2", "QB3.7.3")),
    SlotDef("qb3.aerztl_verordnungen", "QB3", "Aktuelle ärztliche Verordnungen", "praxisnachweis", _ONLY_1A,
            None, ("sonstiges",), ("QB3.1.1", "QB3.7.3"), expiry_relevant=True),

    # ── QB4 — Weitere personenbezogene Aspekte (1a + 1b) ────────────────────
    SlotDef("qb4.gewaltschutzkonzept", "QB4", "Gewaltschutz-/Schutzkonzept", "dokument", _ALL,
            "gewaltschutzkonzept", ("sonstiges",), ("QB4.2.2", "QB4.4.2", "QB4.4.4"), expiry_relevant=True),
    # FEM (freiheitsentziehende Maßnahmen, § 1831 BGB) sind pflegerisch-ärztlich →
    # nur 1a. Betreuungsdienste (1b) decken Schutz vor Gewalt/Freiheitseinschränkung
    # über Gewaltschutzkonzept + Meldeprotokoll ab.
    SlotDef("qb4.fem_dokumentation", "QB4", "FEM-Dokumentation inkl. Beschluss", "praxisnachweis", _ONLY_1A,
            "fem_dokumentation", ("sonstiges",), ("QB4.3.1", "QB4.3.2", "QB4.3.3"), expiry_relevant=True),
    SlotDef("qb4.meldeprotokoll_gewalt", "QB4", "Meldeprotokoll Gewalt-/Vernachlässigung", "praxisnachweis", _ALL,
            "meldeprotokoll_gewalt", ("sonstiges",), ("QB4.2.3", "QB4.2.4")),
    SlotDef("qb4.angehoerigen_protokoll", "QB4", "Angehörigen-Kommunikation / Beratung", "praxisnachweis", _ALL,
            "angehoerigen_kommunikationsprotokoll", ("sonstiges",), ("QB4.1.1", "QB4.1.2", "QB4.1.3")),
    SlotDef("qb4.schulung_gewaltpraevention", "QB4", "Schulungsnachweise Gewaltprävention", "praxisnachweis", _ALL,
            None, ("fortbildungsnachweis",), ("QB4.2.1", "QB4.4.3")),

    # ── QB5 — Organisatorische Aspekte (1a + 1b) ────────────────────────────
    SlotDef("qb5.qm_handbuch", "QB5", "QM-Handbuch", "dokument", _ALL,
            "qm_handbuch", ("qm_handbuch",), ("QB5.1.1", "QB5.1.3"), expiry_relevant=True),
    SlotDef("qb5.audit_protokolle", "QB5", "Audit-/Qualitätszirkel-Protokolle", "praxisnachweis", _ALL,
            None, ("sonstiges", "risikomanagement"), ("QB5.1.2", "QB5.1.3")),
    SlotDef("qb5.fortbildungsplan", "QB5", "Fortbildungsplan", "dokument", _ALL,
            "fortbildungsplan", ("fortbildungsnachweis",), ("QB5.2.2",), expiry_relevant=True),
    SlotDef("qb5.fortbildungsnachweise", "QB5", "Fortbildungsnachweise / Teilnehmerlisten", "praxisnachweis", _ALL,
            "fortbildungsnachweis_register", ("fortbildungsnachweis",), ("QB5.2.3", "QB5.4.2")),
    SlotDef("qb5.personalakten_quali", "QB5", "Personalakten / Qualifikationsnachweise", "praxisnachweis", _ALL,
            None, ("sonstiges",), ("QB5.2.1", "QB5.3.1")),
    SlotDef("qb5.einarbeitungskonzept", "QB5", "Einarbeitungskonzept", "dokument", _ALL,
            "einarbeitungskonzept", ("sonstiges",), ("QB5.2.4",), expiry_relevant=True),
    SlotDef("qb5.qualifikationsmatrix", "QB5", "Qualifikationsmatrix", "dokument", _ALL,
            "qualifikationsmatrix", ("sonstiges",), ("QB5.2.1", "QB5.5.1")),
    SlotDef("qb5.stellenbeschreibung", "QB5", "Stellenbeschreibung(en)", "dokument", _ALL,
            "stellenbeschreibung", ("sonstiges",), ("QB5.3.1", "QB5.3.3")),
    SlotDef("qb5.organigramm", "QB5", "Organigramm", "dokument", _ALL,
            "organigramm", ("sonstiges",), ("QB5.3.1",)),
    SlotDef("qb5.bestellung_leitung", "QB5", "Bestellungsurkunde verantwortliche Leitung", "praxisnachweis", _ALL,
            None, ("sonstiges",), ("QB5.3.1",)),
    # B5: Urkunden der weiteren Beauftragten (QMB, Hygiene, DSB, MP, BtM,
    # Gefahrstoffe, stellv. PDL) — bewusste Coverage-Nenner-Erweiterung.
    # Befuellt durch den Bestellungsurkunden-Generator (bestellung_cert_service)
    # oder per Upload bestehender Urkunden.
    SlotDef("qb5.bestellungen_beauftragte", "QB5", "Bestellungen/Benennungen der Beauftragten", "dokument", _ALL,
            None, ("bestellungsurkunde", "sonstiges"), ("QB5.3.1",)),
    SlotDef("qb5.vertretungsregelung", "QB5", "Vertretungsregelung", "praxisnachweis", _ALL,
            None, ("sonstiges",), ("QB5.3.3", "QB5.5.2")),
    SlotDef("qb5.hygieneplan", "QB5", "Hygieneplan", "dokument", _ALL,
            "hygieneplan", ("hygieneplan",), ("QB5.4.1",), expiry_relevant=True),
    SlotDef("qb5.desinfektionsplan", "QB5", "Desinfektions-/Reinigungsplan", "dokument", _ALL,
            "desinfektionsplan", ("hygieneplan",), ("QB5.4.1", "QB5.4.3"), expiry_relevant=True),
    SlotDef("qb5.hygiene_begehung", "QB5", "Hygienebegehungs-/Kontrollprotokolle", "praxisnachweis", _ALL,
            None, ("hygieneplan",), ("QB5.4.3",)),
    SlotDef("qb5.dienst_tourenplan", "QB5", "Dienst- und Tourenplan", "praxisnachweis", _ALL,
            "dienst_tourenplan", ("dienstplan",), ("QB5.5.1", "QB5.5.2", "QB5.5.3"), expiry_relevant=True),
    SlotDef("qb5.beschwerdemanagement", "QB5", "Beschwerdemanagement (Formular + Register)", "dokument", _ALL,
            "beschwerdeformular", ("beschwerdemanagement",), ("QB5.6.1", "QB5.6.2")),
    SlotDef("qb5.risikomanagement_konzept", "QB5", "Risikomanagement-Konzept", "dokument", _ALL,
            "risikomanagement_konzept", ("risikomanagement",), ("QB5.6.3",), expiry_relevant=True),
    SlotDef("qb5.cirs", "QB5", "CIRS-Meldebogen / -Auswertung", "praxisnachweis", _ALL,
            "cirs_meldebogen", ("risikomanagement",), ("QB5.6.3",)),
    SlotDef("qb5.datenschutzkonzept", "QB5", "Datenschutzkonzept", "dokument", _ALL,
            "datenschutzkonzept", ("sonstiges",), ("QB5.6.4",), expiry_relevant=True),
    SlotDef("qb5.notfallplan", "QB5", "Notfall-/Eskalationsplan", "dokument", _ALL,
            "notfallplan", ("sonstiges",), ("QB1.3.1",), expiry_relevant=True),
    SlotDef("qb5.verfahrensanweisung_sop", "QB5", "Verfahrensanweisung (SOP)", "dokument", _ALL,
            "verfahrensanweisung_sop", ("sonstiges",), ("QB5.1.1",), expiry_relevant=True),
]

_SLOT_BY_KEY: dict[str, SlotDef] = {s.slot_key: s for s in MAPPE_SLOTS}
# Reverse-Map: jedes Template ist Generator genau EINES Slots (Default-Slot).
_SLOT_BY_TEMPLATE: dict[str, str] = {
    s.generator_template_id: s.slot_key
    for s in MAPPE_SLOTS
    if s.generator_template_id is not None
}

# Status-Rang (bester gewinnt)
_RANK = {
    "leer": 0,
    "abgelaufen": 1,
    "entwurf": 2,
    "eigendokument": 3,
    "laeuft_ab": 4,
    "freigegeben": 5,
}
# Status, die als "erfüllt" für die Coverage zählen
_FULFILLED = {"freigegeben", "laeuft_ab"}
_EXPIRY_WARN_DAYS = 90


# ── QPR-Feinschliff: prüfteilabhängige QB-Anzeige ───────────────────────────
# 1b hat eine andere QB-Gliederung als 1a (Quelle: docs/qpr-quelle/):
#   1a-QB1 → 1b-QB1 (unabhängig+abhängig zu prüfende Aspekte)
#   1a-QB2 (vereinbarte Leistungen) → 1b-QB1 (Alltagsgestaltung 1.4)
#   1a-QB4 (Angehörige/Gewalt)      → 1b-QB2 (sonstige personenbez. Aspekte)
#   1a-QB5 (QM/Hygiene/Leitung)     → 1b-QB3 (einrichtungsbezogen)
#   1a-QB3 (ärztl. Maßnahmen/HKP)   → entfällt in 1b
_QB_DISPLAY_1B: dict[str, str] = {
    "QB1": "QB1", "QB2": "QB1", "QB3": "QB3", "QB4": "QB2", "QB5": "QB3",
}

QB_TITLES: dict[str, dict[str, str]] = {
    "1a": {
        "QB1": "Unabhängig von vereinbarten Leistungen zu prüfende Aspekte",
        "QB2": "Versorgung im Rahmen der individuell vereinbarten Leistungen",
        "QB3": "Maßnahmen im Rahmen ärztlich verordneter Leistungen",
        "QB4": "Sonstige Qualitätsaspekte in der personenbezogenen Prüfung",
        "QB5": "Qualitätsmanagement und Hygiene (einrichtungsbezogen)",
    },
    "1b": {
        "QB1": "Unabhängig und abhängig von vereinbarten Leistungen zu prüfende Aspekte",
        "QB2": "Sonstige Qualitätsaspekte in der personenbezogenen Prüfung",
        "QB3": "Qualitätsmanagement und Hygiene (einrichtungsbezogen)",
    },
}


def qb_display(qb_key: str | None, pruefteil: str) -> str | None:
    """Anzeige-QB je Prüfteil. 1a = identisch; 1b mappt QB2/QB4/QB5 → QB1/QB2/QB3."""
    if qb_key is None:
        return None
    if pruefteil == "1b":
        return _QB_DISPLAY_1B.get(qb_key, qb_key)
    return qb_key


def qb_title(qb_key: str, pruefteil: str) -> str:
    return QB_TITLES.get(pruefteil, {}).get(qb_key, qb_key)


def get_slot(slot_key: str) -> SlotDef | None:
    return _SLOT_BY_KEY.get(slot_key)


def slot_key_for_template(template_id: str) -> str | None:
    """Default-Slot eines Generator-Templates (für Auto-Zuordnung beim Generieren)."""
    return _SLOT_BY_TEMPLATE.get(template_id)


def slots_for_pruefteil(pruefteil: str) -> list[SlotDef]:
    return [s for s in MAPPE_SLOTS if pruefteil in s.required_for]


def _docs_for_slot(slot: SlotDef, docs) -> list:
    """Dokumente, die diesen Slot füllen: explizit via slot_key, sonst Fallback
    (qb_key + doc_type + passende Herkunft)."""
    explicit = [d for d in docs if getattr(d, "slot_key", None) == slot.slot_key]
    if explicit:
        return explicit
    # Fallback nur für Dokumente OHNE slot_key (Altbestand / nicht zugeordnet)
    out = []
    for d in docs:
        if getattr(d, "slot_key", None):
            continue
        if d.qb_key != slot.qb_key:
            continue
        if slot.accepts_doc_types and d.doc_type not in slot.accepts_doc_types:
            continue
        if slot.generator_template_id and d.generator_template_id:
            # generierter Entwurf nur dem Slot seines Templates zuordnen
            if d.generator_template_id != slot.generator_template_id:
                continue
        out.append(d)
    return out


def _doc_status(slot: SlotDef, doc, today: date) -> str:
    released = getattr(doc, "released_at", None)
    if released is None:
        return "entwurf" if doc.generator_template_id else "eigendokument"
    if slot.expiry_relevant and doc.valid_until is not None:
        delta = (doc.valid_until - today).days
        if delta < 0:
            return "abgelaufen"
        if delta <= _EXPIRY_WARN_DAYS:
            return "laeuft_ab"
    return "freigegeben"


def slot_status(slot: SlotDef, pruefteil: str, docs, today: date) -> str:
    """Berechnet den Status eines Slots (bestes zugeordnetes Dokument gewinnt)."""
    if pruefteil not in slot.required_for:
        return "nicht_erforderlich"
    relevant = _docs_for_slot(slot, docs)
    if not relevant:
        return "leer"
    best = "leer"
    for d in relevant:
        s = _doc_status(slot, d, today)
        if _RANK[s] > _RANK[best]:
            best = s
    return best


def compute_slots(pruefteil: str, docs, today: date) -> list[dict]:
    """Status je Slot inkl. zugeordneter Dokumente (für GET /api/mappe/slots)."""
    from app.services import doc_requirements  # lazy: vermeidet Import-Zyklus
    result = []
    for slot in slots_for_pruefteil(pruefteil):
        relevant = _docs_for_slot(slot, docs)
        # `qb_key` ist die prüfteilabhängige Anzeige-QB (1b: QB4→QB2, QB5→QB3),
        # damit Konsumenten (Slot-Matrix-Gruppierung, Coverage-Listen) die echte
        # 1b-Gliederung QB1/QB2/QB3 sehen — nicht die interne 1a-Gliederung
        # QB4/QB5 (#29). Die interne 1a-QB bleibt als `qb_internal` erhalten.
        disp = qb_display(slot.qb_key, pruefteil)
        result.append({
            "slot_key": slot.slot_key,
            "qb_key": disp,
            "qb_internal": slot.qb_key,
            "qb_display": disp,
            "title": slot.title,
            "kind": slot.kind,
            "status": slot_status(slot, pruefteil, docs, today),
            "required": True,
            "expiry_relevant": slot.expiry_relevant,
            "generator_template_id": slot.generator_template_id,
            "can_generate": slot.generator_template_id is not None,
            "upload_hint": _upload_hint(slot),
            "accepts_doc_types": list(slot.accepts_doc_types),
            "item_codes": list(slot.item_codes),
            "requirements": doc_requirements.requirements_for_slot(slot.slot_key, pruefteil),
            "documents": [
                {
                    "id": d.id,
                    "title": d.title,
                    "is_generated": d.generator_template_id is not None,
                    "released_at": getattr(d, "released_at", None),
                    "valid_until": d.valid_until,
                    "doc_status": _doc_status(slot, d, today),
                    # Lifecycle-Status + Version (für Workflow-Buttons in der Slot-Ansicht)
                    "status": getattr(d, "status", "entwurf"),
                    "version": getattr(d, "version", 1),
                }
                for d in relevant
            ],
        })
    return result


def compute_coverage(pruefteil: str, docs, today: date) -> dict:
    """Soll-Ist-Abdeckung der Mappe (für GET /api/mappe/coverage)."""
    slots = slots_for_pruefteil(pruefteil)
    qb_buckets: dict[str, dict] = {}
    total = fulfilled = in_progress = 0
    expiring_items: list[dict] = []
    expired_items: list[dict] = []

    def _best_valid_until(slot):
        vus = [d.valid_until for d in _docs_for_slot(slot, docs) if d.valid_until]
        return max(vus).isoformat() if vus else None

    for slot in slots:
        st = slot_status(slot, pruefteil, docs, today)
        total += 1
        is_fulfilled = st in _FULFILLED
        if is_fulfilled:
            fulfilled += 1
        if st in ("entwurf", "eigendokument"):
            in_progress += 1
        if st == "laeuft_ab":
            expiring_items.append({
                "slot_key": slot.slot_key, "qb_key": slot.qb_key,
                "title": slot.title, "valid_until": _best_valid_until(slot),
            })
        if st == "abgelaufen":
            expired_items.append({
                "slot_key": slot.slot_key, "qb_key": slot.qb_key,
                "title": slot.title, "valid_until": _best_valid_until(slot),
            })

        disp = qb_display(slot.qb_key, pruefteil)
        b = qb_buckets.setdefault(disp, {
            "qb_key": disp, "slots_required": 0, "slots_fulfilled": 0,
            "status_counts": {},
        })
        b["slots_required"] += 1
        if is_fulfilled:
            b["slots_fulfilled"] += 1
        b["status_counts"][st] = b["status_counts"].get(st, 0) + 1

    for b in qb_buckets.values():
        b["coverage_percent"] = (
            round(100 * b["slots_fulfilled"] / b["slots_required"])
            if b["slots_required"] else 0
        )

    return {
        "pruefteil": pruefteil,
        "overall": {
            "slots_required": total,
            "slots_fulfilled": fulfilled,
            "slots_in_progress": in_progress,
            "coverage_percent": round(100 * fulfilled / total) if total else 0,
            "draft_coverage_percent": (
                round(100 * (fulfilled + in_progress) / total) if total else 0
            ),
        },
        "by_qb": [qb_buckets[k] for k in sorted(qb_buckets)],
        "warnings": {"expiring_soon": expiring_items, "expired": expired_items},
    }
