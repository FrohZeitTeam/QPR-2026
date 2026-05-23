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

# item_codes, für die ein Check existiert (Frontend zeigt nur dafür die Ampel).
CHECKABLE_ITEM_CODES = {"QB5.3.1", "QB5.3.2", "QB5.3.3", "QB5.3.6"}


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


def check_for_item(item_code: str, org_id: int, db: Session) -> dict[str, Any] | None:
    """Liefert das Check-Ergebnis für eine Frage oder None, wenn kein Check existiert.

    status: "ok" (grün) | "warnung" (gelb) | "fehlt" (rot)
    """
    if item_code not in CHECKABLE_ITEM_CODES:
        return None

    members = _active_members(db, org_id)

    if item_code == "QB5.3.1":
        leitungen = [m for m in members if _has_function(m, "leitung")]
        if not leitungen:
            return _result(
                "fehlt",
                "Keine Pflegedienstleitung im Mitarbeiterstamm hinterlegt. "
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

    if item_code == "QB5.3.2":
        leitungen = [m for m in members if _has_function(m, "leitung")]
        if leitungen:
            return _result(
                "ok",
                "Pflegedienstleitung im Stamm hinterlegt. Bitte SV-Nachweis/Arbeitsvertrag in der Mappe ablegen.",
                [{"name": m.full_name, "ok": True, "note": ""} for m in leitungen],
            )
        return _result(
            "fehlt",
            "Pflegedienstleitung nicht im Mitarbeiterstamm hinterlegt — anlegen und "
            "Qualifikationsnachweis hochladen.",
        )

    if item_code == "QB5.3.3":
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

    if item_code == "QB5.3.6":
        fachkraefte = [
            m for m in members
            if _has_function(m, "pflegefachkraft") or _has_function(m, "leitung")
        ]
        if fachkraefte:
            return _result(
                "ok",
                f"{len(fachkraefte)} Pflegefachkraft/-kräfte im aktiven Stamm — qualifikationsgerechte "
                "Tourenbesetzung möglich.",
            )
        return _result(
            "fehlt",
            "Keine Pflegefachkräfte im aktiven Mitarbeiterstamm — für SGB-V-Leistungen je Tour "
            "ist mindestens eine Fachkraft erforderlich.",
        )

    return None
