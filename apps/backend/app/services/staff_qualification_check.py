"""Mitarbeiter-Qualifikations-Check (QM-Konzept Prinzip 5).

Prüft Qualifikations-/Personalfragen des Readiness-Checks automatisch gegen den
Mitarbeiterstamm (StaffMember), statt den Nutzer raten zu lassen. Liefert je
Frage einen Ampel-Status (ok/warnung/fehlt) + verständliche Begründung.

Quelle der Prüflogik: docs/konzept/qm-audit/1a-qb5.md (Abschnitt 4a).
"""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.models.staff_member import StaffMember

# Mindest-Weiterbildungsstunden für die verantwortliche Pflegefachkraft (§ 71 Abs. 3 SGB XI)
_LEITUNG_MIN_UE = 460
# Mindest-Berufserfahrung Leitung (Jahre)
_LEITUNG_MIN_YEARS = 2
# Qualifizierung Betreuungskraft (§ 53b SGB XI Richtlinie): 160–173 UE
_BETREUUNG_MIN_UE = 160

# item_codes mit Check, je Prüfteil (item_codes kollidieren über Prüfteile!).
_CHECKABLE_1A = {"QB5.3.1", "QB5.3.2", "QB5.3.3", "QB5.3.6"}
_CHECKABLE_1B = {"QB3.3.1", "QB3.3.2", "QB3.3.3", "QB3.3.4"}
# Union für die Frontend-Referenz (das Backend entscheidet prüfteil-genau).
CHECKABLE_ITEM_CODES = _CHECKABLE_1A | _CHECKABLE_1B


def _active_members(db: Session, org_id: int) -> list[StaffMember]:
    return (
        db.query(StaffMember)
        .filter(
            StaffMember.org_id == org_id,
            StaffMember.is_active.is_(True),
            StaffMember.deleted_at.is_(None),
        )
        .all()
    )


def _has_function(m: StaffMember, fn: str) -> bool:
    return fn in (m.functions or [])


def _years_since(d: date | None) -> float | None:
    if not d:
        return None
    today = date.today()
    return (today - d).days / 365.25


def _result(status: str, message: str, members: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"status": status, "message": message, "members": members or []}


def _check_leitung_qualifikation(members: list[StaffMember]) -> dict[str, Any]:
    leitungen = [m for m in members if _has_function(m, "leitung")]
    if not leitungen:
        return _result(
            "fehlt",
            "Keine verantwortliche Leitung im Mitarbeiterstamm hinterlegt. "
            "Bitte eine Person mit der Funktion Leitung anlegen.",
        )
    detail: list[dict[str, Any]] = []
    all_ok = True
    for m in leitungen:
        notes = []
        ok = True
        if not (m.primary_qualification or "").strip():
            notes.append("Qualifikation fehlt"); ok = False
        ue = m.weiterbildung_ue or 0
        if ue < _LEITUNG_MIN_UE:
            notes.append(f"Weiterbildung {ue} UE (≥ {_LEITUNG_MIN_UE} UE erforderlich)"); ok = False
        yrs = _years_since(m.employment_date)
        if yrs is not None and yrs < _LEITUNG_MIN_YEARS:
            notes.append(f"Berufserfahrung < {_LEITUNG_MIN_YEARS} Jahre"); ok = False
        detail.append({"name": m.full_name, "ok": ok, "note": ", ".join(notes) or "Anforderungen erfüllt"})
        all_ok = all_ok and ok
    if all_ok:
        return _result("ok", "Leitungsqualifikation nach § 71 SGB XI im System belegt.", detail)
    return _result(
        "warnung",
        "Leitung hinterlegt, aber Qualifikationsangaben unvollständig — bitte im "
        "Mitarbeiterprofil ergänzen oder Nachweise hochladen.",
        detail,
    )


def _check_leitung_exists(members: list[StaffMember]) -> dict[str, Any]:
    leitungen = [m for m in members if _has_function(m, "leitung")]
    if leitungen:
        return _result(
            "ok",
            "Verantwortliche Leitung im Stamm hinterlegt. Bitte SV-Nachweis/Arbeitsvertrag in der Mappe ablegen.",
            [{"name": m.full_name, "ok": True, "note": ""} for m in leitungen],
        )
    return _result(
        "fehlt",
        "Verantwortliche Leitung nicht im Mitarbeiterstamm hinterlegt — anlegen und "
        "Qualifikationsnachweis hochladen.",
    )


def _check_stellv(members: list[StaffMember]) -> dict[str, Any]:
    stellv = [m for m in members if _has_function(m, "stellv_leitung")]
    if stellv:
        return _result(
            "ok",
            "Stellvertretung der Leitung im Stamm hinterlegt.",
            [{"name": m.full_name, "ok": True, "note": ""} for m in stellv],
        )
    return _result(
        "warnung",
        "Keine Stellvertretung hinterlegt — bitte Stellvertretung im Mitarbeiterstamm "
        "anlegen und Vertretungsregelung hochladen.",
    )


def _check_fachkraftquote(members: list[StaffMember]) -> dict[str, Any]:
    fachkraefte = [
        m for m in members
        if _has_function(m, "pflegefachkraft") or _has_function(m, "leitung")
        or _has_function(m, "verantwortliche_fachkraft")
    ]
    if fachkraefte:
        return _result(
            "ok",
            f"{len(fachkraefte)} Fachkraft/-kräfte im aktiven Stamm — qualifikationsgerechte "
            "Einsatzbesetzung möglich.",
        )
    return _result(
        "fehlt",
        "Keine Fachkräfte im aktiven Mitarbeiterstamm — für die fachgerechte Versorgung "
        "ist mindestens eine qualifizierte Fachkraft erforderlich.",
    )


def _check_betreuungskraefte(members: list[StaffMember]) -> dict[str, Any]:
    bk = [m for m in members if _has_function(m, "betreuungskraft")]
    if not bk:
        return _result(
            "fehlt",
            "Keine Betreuungskräfte im Mitarbeiterstamm hinterlegt — bitte qualifizierte "
            "Betreuungskräfte (§ 53b SGB XI) anlegen.",
        )
    detail = []
    all_ok = True
    for m in bk:
        ue = m.weiterbildung_ue or 0
        ok = ue >= _BETREUUNG_MIN_UE
        note = "Qualifizierung belegt" if ok else f"Qualifizierung {ue} UE (≥ {_BETREUUNG_MIN_UE} UE erforderlich)"
        detail.append({"name": m.full_name, "ok": ok, "note": note})
        all_ok = all_ok and ok
    if all_ok:
        return _result("ok", "Qualifizierung der Betreuungskräfte nach § 53b SGB XI im System belegt.", detail)
    return _result(
        "warnung",
        "Betreuungskräfte hinterlegt, aber Qualifizierungs-Stunden unvollständig — bitte ergänzen.",
        detail,
    )


def check_for_item(item_code: str, org_id: int, db: Session) -> dict[str, Any] | None:
    """Liefert das Check-Ergebnis für eine Frage oder None, wenn kein Check existiert.

    Prüfteil-genau (item_codes kollidieren über Prüfteile).
    status: "ok" (grün) | "warnung" (gelb) | "fehlt" (rot)
    """
    from app.repositories.organization_repository import get_organization_by_id

    org = get_organization_by_id(db, org_id)
    pruefteil = getattr(org, "pruefteil", "1a") if org else "1a"
    members = _active_members(db, org_id)

    if pruefteil == "1b":
        if item_code not in _CHECKABLE_1B:
            return None
        if item_code == "QB3.3.1":
            # Verantwortliche Fachkraft des Betreuungsdienstes (§ 71 SGB XI analog)
            return _check_leitung_qualifikation(members)
        if item_code == "QB3.3.2":
            return _check_leitung_exists(members)
        if item_code == "QB3.3.3":
            # Qualifizierung der eingesetzten Betreuungskräfte (§ 53b SGB XI)
            return _check_betreuungskraefte(members)
        if item_code == "QB3.3.4":
            return _check_fachkraftquote(members)
        return None

    # 1a
    if item_code not in _CHECKABLE_1A:
        return None
    if item_code == "QB5.3.1":
        return _check_leitung_qualifikation(members)
    if item_code == "QB5.3.2":
        return _check_leitung_exists(members)
    if item_code == "QB5.3.3":
        return _check_stellv(members)
    if item_code == "QB5.3.6":
        return _check_fachkraftquote(members)
    return None
