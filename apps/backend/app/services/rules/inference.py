"""inference — InferenceRule-Registry (P2 §6.1/§6.8, 01-arch §3.2).

Bedingung→Folgerung über Fakten/Antworten, ausgewertet als reine Funktion gegen
``Facts`` (P1). Hier liegt die FACHLOGIK der Referenzregeln:
- ``staff_quali`` (§71/§53b-Schwellwerte — bleiben HIER, nicht in facts) als
  verhaltensgleiche Ablösung von ``staff_qualification_check.check_for_item``.
- ``event_nachweis`` (dokumentierte Ereignisse als lebender Nachweis).
- ``doc_belegt`` (freigegebenes Dokument hebt ein Item auf „belegt").

Alle ``evaluate``-Callables sind PUR: ``(Facts, Catalog) -> list[Derivation]``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from collections.abc import Callable

# Signal-Strings (Spiegel von readiness_engine, ohne Import-Zyklus).
_STARK = "stark"
_TEIL = "teil"
_OFFEN = "offen"

# §71/§53b-Schwellwerte (aus staff_qualification_check — Verhalten bit-genau).
_LEITUNG_MIN_UE = 460
_LEITUNG_MIN_YEARS = 2
_BETREUUNG_MIN_UE = 160

# status (ok/warnung/fehlt) → Signal (stark/teil/offen).
_STATUS_TO_SIGNAL = {"ok": _STARK, "warnung": _TEIL, "fehlt": _OFFEN}


@dataclass(frozen=True)
class Derivation:
    kind: str          # "signal"|"status_nz"|"belegt"|"require_document"|"suggest_prozess"|"answer"
    target: str        # item_code | aspect_code | question_key
    value: Any         # signal-string | bool | template_id | text
    reason: str        # Begründung (Transparenz, Pflicht)
    source_rule: str   # rule_id (Audit/Debug)
    materializable: bool = False   # True → facts_service.apply_derived_facts mappt es


@dataclass(frozen=True)
class InferenceRule:
    rule_id: str
    scope: str                       # "frage_frage"|"leistung_relevanz"|"staff_quali"
                                     #   |"event_nachweis"|"doc_belegt"
    applies_to: tuple[str, ...]      # item_codes/aspect_codes (Glob erlaubt)
    pruefteil: str | None            # None|"1a"|"1b"
    evaluate: Callable[[Any, Any], list[Derivation]]


# ── staff_quali (Referenzregel, §71/§53b-Logik aus staff_qualification_check) ──


def _member_function(m: dict, fn: str) -> bool:
    return fn in (m.get("functions") or [])


def _years_since(value: Any) -> float | None:
    """Jahre seit einem (ISO-)Datum; None falls leer/unparsebar."""
    if not value:
        return None
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return None
    if isinstance(value, datetime):
        value = value.date()
    if not isinstance(value, date):
        return None
    return (date.today() - value).days / 365.25


def _status_leitung_qualifikation(members: list[dict]) -> str:
    """ok/warnung/fehlt für die Leitungs-Qualifikation (§71 SGB XI).

    Verhalten identisch zu staff_qualification_check._check_leitung_qualifikation
    (Status-Ebene): keine Leitung → fehlt; alle Anforderungen erfüllt → ok; sonst
    warnung.
    """
    leitungen = [m for m in members if _member_function(m, "leitung")]
    if not leitungen:
        return "fehlt"
    all_ok = True
    for m in leitungen:
        ok = True
        if not (str(m.get("primary_qualification") or "").strip()):
            ok = False
        ue = m.get("weiterbildung_ue") or 0
        if ue < _LEITUNG_MIN_UE:
            ok = False
        yrs = _years_since(m.get("employment_date"))
        if yrs is not None and yrs < _LEITUNG_MIN_YEARS:
            ok = False
        all_ok = all_ok and ok
    return "ok" if all_ok else "warnung"


def _status_leitung_exists(members: list[dict]) -> str:
    return "ok" if any(_member_function(m, "leitung") for m in members) else "fehlt"


def _status_stellv(members: list[dict]) -> str:
    return "ok" if any(_member_function(m, "stellv_leitung") for m in members) else "warnung"


def _status_fachkraftquote(members: list[dict]) -> str:
    fachkraefte = [
        m for m in members
        if _member_function(m, "pflegefachkraft")
        or _member_function(m, "leitung")
        or _member_function(m, "verantwortliche_fachkraft")
    ]
    return "ok" if fachkraefte else "fehlt"


def _status_betreuungskraefte(members: list[dict]) -> str:
    bk = [m for m in members if _member_function(m, "betreuungskraft")]
    if not bk:
        return "fehlt"
    all_ok = all((m.get("weiterbildung_ue") or 0) >= _BETREUUNG_MIN_UE for m in bk)
    return "ok" if all_ok else "warnung"


# Begründungstexte je Status (kurz, Transparenz-Pflicht AK 8).
_STAFF_REASON = {
    "leitung_quali": {
        "ok": "Leitungsqualifikation nach § 71 SGB XI im System belegt.",
        "warnung": "Leitung hinterlegt, aber Qualifikationsangaben unvollständig.",
        "fehlt": "Keine verantwortliche Leitung im Mitarbeiterstamm hinterlegt.",
    },
    "leitung_exists": {
        "ok": "Verantwortliche Leitung im Mitarbeiterstamm hinterlegt.",
        "fehlt": "Verantwortliche Leitung nicht im Mitarbeiterstamm hinterlegt.",
    },
    "stellv": {
        "ok": "Stellvertretung der Leitung im Stamm hinterlegt.",
        "warnung": "Keine Stellvertretung hinterlegt.",
    },
    "fachkraft": {
        "ok": "Fachkräfte im aktiven Mitarbeiterstamm vorhanden.",
        "fehlt": "Keine Fachkräfte im aktiven Mitarbeiterstamm.",
    },
    "betreuung": {
        "ok": "Qualifizierung der Betreuungskräfte nach § 53b SGB XI im System belegt.",
        "warnung": "Betreuungskräfte hinterlegt, Qualifizierungs-Stunden unvollständig.",
        "fehlt": "Keine Betreuungskräfte im Mitarbeiterstamm hinterlegt.",
    },
}


def _staff_quali(members: list[dict], item_code: str, check: str, reason_key: str, rule_id: str) -> Derivation:
    """Baut die Signal-Derivation aus einem Status-Check."""
    status = check(members)
    signal = _STATUS_TO_SIGNAL[status]
    reason = _STAFF_REASON[reason_key].get(status) or f"Status: {status}"
    return Derivation(
        kind="signal", target=item_code, value=signal,
        reason=reason, source_rule=rule_id,
    )


def _members(facts: Any) -> list[dict]:
    return list(facts.get("staff.members", []) or [])


# 1a — QB5.3.x (Personal/Leitung)
STAFF_QUALI_QB5_3_1 = InferenceRule(
    rule_id="staff_quali.qb5_3_1.leitung_quali", scope="staff_quali",
    applies_to=("QB5.3.1",), pruefteil="1a",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB5.3.1",
        _status_leitung_qualifikation, "leitung_quali", "staff_quali.qb5_3_1.leitung_quali")],
)
STAFF_QUALI_QB5_3_2 = InferenceRule(
    rule_id="staff_quali.qb5_3_2.leitung_exists", scope="staff_quali",
    applies_to=("QB5.3.2",), pruefteil="1a",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB5.3.2",
        _status_leitung_exists, "leitung_exists", "staff_quali.qb5_3_2.leitung_exists")],
)
STAFF_QUALI_QB5_3_3 = InferenceRule(
    rule_id="staff_quali.qb5_3_3.stellv", scope="staff_quali",
    applies_to=("QB5.3.3",), pruefteil="1a",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB5.3.3",
        _status_stellv, "stellv", "staff_quali.qb5_3_3.stellv")],
)
STAFF_QUALI_QB5_3_6 = InferenceRule(
    rule_id="staff_quali.qb5_3_6.fachkraft", scope="staff_quali",
    applies_to=("QB5.3.6",), pruefteil="1a",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB5.3.6",
        _status_fachkraftquote, "fachkraft", "staff_quali.qb5_3_6.fachkraft")],
)

# 1b — QB3.3.x (Betreuungsdienst: Personal/Qualifizierung)
STAFF_QUALI_QB3_3_1 = InferenceRule(
    rule_id="staff_quali.qb3_3_1.leitung_quali", scope="staff_quali",
    applies_to=("QB3.3.1",), pruefteil="1b",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB3.3.1",
        _status_leitung_qualifikation, "leitung_quali", "staff_quali.qb3_3_1.leitung_quali")],
)
STAFF_QUALI_QB3_3_2 = InferenceRule(
    rule_id="staff_quali.qb3_3_2.leitung_exists", scope="staff_quali",
    applies_to=("QB3.3.2",), pruefteil="1b",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB3.3.2",
        _status_leitung_exists, "leitung_exists", "staff_quali.qb3_3_2.leitung_exists")],
)
STAFF_QUALI_QB3_3_3 = InferenceRule(
    rule_id="staff_quali.qb3_3_3.betreuung", scope="staff_quali",
    applies_to=("QB3.3.3",), pruefteil="1b",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB3.3.3",
        _status_betreuungskraefte, "betreuung", "staff_quali.qb3_3_3.betreuung")],
)
STAFF_QUALI_QB3_3_4 = InferenceRule(
    rule_id="staff_quali.qb3_3_4.fachkraft", scope="staff_quali",
    applies_to=("QB3.3.4",), pruefteil="1b",
    evaluate=lambda f, c: [_staff_quali(_members(f), "QB3.3.4",
        _status_fachkraftquote, "fachkraft", "staff_quali.qb3_3_4.fachkraft")],
)


# Mapping (pruefteil, item_code) → Status-Check (für die Parity-Tests gegen
# staff_qualification_check.check_for_item). Single Source der staff_quali-Codes.
STAFF_QUALI_CHECKS: dict[tuple[str, str], Callable[[list[dict]], str]] = {
    ("1a", "QB5.3.1"): _status_leitung_qualifikation,
    ("1a", "QB5.3.2"): _status_leitung_exists,
    ("1a", "QB5.3.3"): _status_stellv,
    ("1a", "QB5.3.6"): _status_fachkraftquote,
    ("1b", "QB3.3.1"): _status_leitung_qualifikation,
    ("1b", "QB3.3.2"): _status_leitung_exists,
    ("1b", "QB3.3.3"): _status_betreuungskraefte,
    ("1b", "QB3.3.4"): _status_fachkraftquote,
}


# ── event_nachweis (1a QB1.3: dokumentierte Ereignisse als lebender Nachweis) ──
EVENT_NACHWEIS_QB1_3 = InferenceRule(
    rule_id="event_nachweis.qb1_3.stuerze", scope="event_nachweis",
    applies_to=("QB1.3.*",), pruefteil="1a",
    evaluate=lambda f, c: (
        [Derivation("belegt", "QB1.3.1", True,
            reason="Sturzereignisse dokumentiert (Sturzprotokoll als lebender Nachweis).",
            source_rule="event_nachweis.qb1_3.stuerze")]
        if f.match("event.QB1.*") or (f.get("event.by_qb", {}) or {}).get("QB1")
        else []
    ),
)


# ── doc_belegt (freigegebenes Dokument → Item belegt; Entwurf belegt NICHT) ────
# Mappt freigegebene slot_keys/template_ids auf item_codes. Generische Regel:
# Sie liest doc.released_slots / doc.released_templates aus Facts. Item-Zuordnung
# über item_template_map (Vorlage → Items) bzw. den slot_key selbst.
def _doc_belegt_eval(f: Any, c: Any) -> list[Derivation]:
    from app.services.item_template_map import items_for_template

    out: list[Derivation] = []
    pruefteil = getattr(c, "pruefteil", None) if c is not None else None
    released_templates = list(f.get("doc.released_templates", []) or [])
    seen: set[str] = set()
    for tpl in released_templates:
        for code in items_for_template(tpl, pruefteil):
            if code in seen:
                continue
            seen.add(code)
            out.append(Derivation(
                "belegt", code, True,
                reason=f"Freigegebenes Dokument {tpl} belegt diesen Prüfpunkt.",
                source_rule="doc_belegt.released_template",
            ))
    return out


DOC_BELEGT = InferenceRule(
    rule_id="doc_belegt.released_template", scope="doc_belegt",
    applies_to=("QB*",), pruefteil=None,
    evaluate=_doc_belegt_eval,
)


# ── Registry ──────────────────────────────────────────────────────────────────
INFERENCE_RULES: list[InferenceRule] = [
    STAFF_QUALI_QB5_3_1, STAFF_QUALI_QB5_3_2, STAFF_QUALI_QB5_3_3, STAFF_QUALI_QB5_3_6,
    STAFF_QUALI_QB3_3_1, STAFF_QUALI_QB3_3_2, STAFF_QUALI_QB3_3_3, STAFF_QUALI_QB3_3_4,
    EVENT_NACHWEIS_QB1_3,
    DOC_BELEGT,
]
