"""Weiterbildungs-Tracker-Queries — geteilt von Alerts-API, Prüfmodus-Lage
und Auto-Pilot-Sammelmail.

WICHTIG (R15-2): Für Mahnungen zählt je (Mitarbeiter:in, Typ) NUR der neueste
Eintrag (MAX(gueltig_bis)) — ältere Einträge sind Historie. Sonst mahnt das
System einen abgelaufenen Alt-Nachweis an, obwohl die Auffrischung längst
dokumentiert ist, und die Erinnerungen werden als Falschalarm ignoriert.
"""
from __future__ import annotations

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.staff_member import StaffMember


def list_latest_per_person_typ(
    db: Session, org_id: int
) -> list[tuple[MitarbeiterWeiterbildung, StaffMember]]:
    """Neuester Eintrag je (Mitarbeiter:in, Typ) für aktive Mitarbeitende.

    Sortiert nach gueltig_bis aufsteigend (dringendstes zuerst). Bei mehreren
    Einträgen mit identischem maximalem gueltig_bis wird einer dedupliziert.
    """
    latest = (
        db.query(
            MitarbeiterWeiterbildung.mitarbeiter_id.label("mid"),
            MitarbeiterWeiterbildung.weiterbildungs_typ.label("typ"),
            func.max(MitarbeiterWeiterbildung.gueltig_bis).label("max_bis"),
        )
        .filter(MitarbeiterWeiterbildung.org_id == org_id)
        .group_by(
            MitarbeiterWeiterbildung.mitarbeiter_id,
            MitarbeiterWeiterbildung.weiterbildungs_typ,
        )
        .subquery()
    )
    rows = (
        db.query(MitarbeiterWeiterbildung, StaffMember)
        .join(
            latest,
            (MitarbeiterWeiterbildung.mitarbeiter_id == latest.c.mid)
            & (MitarbeiterWeiterbildung.weiterbildungs_typ == latest.c.typ)
            & (MitarbeiterWeiterbildung.gueltig_bis == latest.c.max_bis),
        )
        .join(StaffMember, StaffMember.id == MitarbeiterWeiterbildung.mitarbeiter_id)
        .filter(
            MitarbeiterWeiterbildung.org_id == org_id,
            StaffMember.deleted_at.is_(None),
        )
        .order_by(MitarbeiterWeiterbildung.gueltig_bis.asc())
        .all()
    )
    # Identisches max-Datum doppelt erfasst → nur ein Alert je (MA, Typ).
    seen: set[tuple[int, str]] = set()
    out: list[tuple[MitarbeiterWeiterbildung, StaffMember]] = []
    for wb, sm in rows:
        key = (wb.mitarbeiter_id, wb.weiterbildungs_typ)
        if key in seen:
            continue
        seen.add(key)
        out.append((wb, sm))
    return out


def list_due_latest(
    db: Session, org_id: int, horizon: date
) -> list[tuple[MitarbeiterWeiterbildung, StaffMember]]:
    """Mahn-relevante Einträge: neuester je (MA, Typ) mit gueltig_bis <= horizon."""
    return [
        (wb, sm)
        for wb, sm in list_latest_per_person_typ(db, org_id)
        if wb.gueltig_bis <= horizon
    ]
