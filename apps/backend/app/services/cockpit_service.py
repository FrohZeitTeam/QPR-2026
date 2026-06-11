"""Fristen-Wächter / „Heute"-Überblick (#14).

Aggregiert den Tages-Blick eines Dienstes: ablaufende/abgelaufene Dokumente und
offene/überfällige Maßnahmen → ein ruhiger „heute ist alles grün" oder eine kurze,
konkrete Liste „das braucht heute Ihre Aufmerksamkeit". Rein lesend, org-scoped.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from datetime import timedelta

from app.models.event import Event, EventAction
from app.models.pruefung_termin import PruefungTermin
from app.repositories import document_repository, weiterbildung_repository

# Fenster: Dokumente gelten ab 30 Tagen vor Frist als „bald fällig" (deckt sich mit
# den Erinnerungsfenstern des expiry_reminder_service), Maßnahmen ab 7 Tagen,
# Weiterbildungs-Nachweise ab 30 Tagen (= Tracker-/Alert-Fenster).
DOC_SOON_DAYS = 30
ACTION_SOON_DAYS = 7
WB_SOON_DAYS = 30
_RELEASED = {"freigegeben", "abgelaufen"}


def _doc_frist(doc) -> date | None:
    """Maßgebliche Frist eines Dokuments: Wiedervorlage (review_date) sonst Gültig-bis."""
    return doc.review_date or doc.valid_until


def today_overview(db: Session, org_id: int, *, now: datetime | None = None) -> dict[str, Any]:
    today = (now or datetime.utcnow()).date()

    # ── Dokumente mit Frist (nur freigegebene/abgelaufene; neueste Version) ──────
    dokumente: list[dict[str, Any]] = []
    for d in document_repository.list_docs(db, org_id, latest_only=True):
        if d.status not in _RELEASED:
            continue
        frist = _doc_frist(d)
        if frist is None:
            continue
        tage = (frist - today).days
        if tage < 0:
            kind = "abgelaufen"
        elif tage <= DOC_SOON_DAYS:
            kind = "faellig"
        else:
            continue
        dokumente.append({
            "id": d.id,
            "title": d.title,
            "qb_key": d.qb_key,
            "doc_type": d.doc_type,
            "frist": frist,
            "tage_bis": tage,
            "kind": kind,
        })

    # ── Offene Maßnahmen mit Fälligkeit (über alle Ereignisse der Org) ───────────
    massnahmen: list[dict[str, Any]] = []
    rows = (
        db.query(EventAction, Event.title)
        .join(Event, Event.id == EventAction.event_id)
        .filter(
            Event.org_id == org_id,
            EventAction.done_at.is_(None),
            EventAction.due_date.isnot(None),
        )
        .all()
    )
    for action, event_title in rows:
        tage = (action.due_date - today).days
        if tage < 0:
            kind = "ueberfaellig"
        elif tage <= ACTION_SOON_DAYS:
            kind = "faellig"
        else:
            continue
        massnahmen.append({
            "id": action.id,
            "event_id": action.event_id,
            "event_title": event_title,
            "action_text": action.action_text,
            "due_date": action.due_date,
            "tage_bis": tage,
            "kind": kind,
        })

    # ── Ablaufende Pflicht-Weiterbildungen (neuester Eintrag je MA+Typ) ──────────
    weiterbildungen: list[dict[str, Any]] = []
    for wb, sm in weiterbildung_repository.list_due_latest(
        db, org_id, today + timedelta(days=WB_SOON_DAYS)
    ):
        tage = (wb.gueltig_bis - today).days
        weiterbildungen.append({
            "mitarbeiter_id": wb.mitarbeiter_id,
            "mitarbeiter_name": sm.full_name,
            "weiterbildungs_typ": wb.weiterbildungs_typ,
            "gueltig_bis": wb.gueltig_bis,
            "tage_bis": tage,
            "kind": "abgelaufen" if tage < 0 else "faellig",
        })

    # ── Prüfungstermin im 30-Tage-Fenster ────────────────────────────────────────
    pruefung_in_tagen: int | None = None
    termin_row = (
        db.query(PruefungTermin).filter(PruefungTermin.org_id == org_id).first()
    )
    if termin_row is not None:
        delta = (termin_row.termin - today).days
        if 0 <= delta <= DOC_SOON_DAYS:
            pruefung_in_tagen = delta

    # Dringendstes zuerst (kleinste/negativste Restzeit oben).
    dokumente.sort(key=lambda x: x["tage_bis"])
    massnahmen.sort(key=lambda x: x["tage_bis"])
    weiterbildungen.sort(key=lambda x: x["tage_bis"])

    total = len(dokumente) + len(massnahmen) + len(weiterbildungen)
    return {
        "alles_gruen": total == 0 and pruefung_in_tagen is None,
        "total": total,
        "dokumente": dokumente,
        "massnahmen": massnahmen,
        "weiterbildungen": weiterbildungen,
        "pruefung_in_tagen": pruefung_in_tagen,
    }
