"""Repository für OrgPflichtStatus (Issue #246).

Alle Schreib-Operationen erzeugen automatisch einen History-Eintrag im
org_pflicht_status_history (Append-Only). Damit ist jede Status-Änderung
audit-fest.
"""
from __future__ import annotations

from datetime import datetime
from collections.abc import Iterable, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.org_pflicht_status import OrgPflichtStatus, OrgPflichtStatusHistory


def get_by_org(
    db: Session,
    org_id: int,
    *,
    with_user_override: bool = False,
) -> Sequence[OrgPflichtStatus]:
    """Lädt alle Status-Zeilen einer Org.

    Issue #223 — Performance-Tweak: Wenn der Aufrufer die Override-User-Emails
    auflösen wird (Score, Audit-Sweeps, Detail-Anreicherung), kann er
    `with_user_override=True` setzen — dann wird die ``user_override``-
    Relationship via ``selectinload`` in EINER zusätzlichen ``WHERE users.id
    IN (...)``-Query mitgeladen, statt pro Zeile einen Einzel-SELECT
    abzusetzen. Die getroffene Lookup-Query nutzt zudem den Composite-Index
    ``ix_org_pflicht_status_org_pflicht (org_id, pflicht_id)``.
    """
    q = select(OrgPflichtStatus).where(OrgPflichtStatus.org_id == org_id)
    if with_user_override:
        q = q.options(selectinload(OrgPflichtStatus.user_override))
    return db.execute(q).scalars().all()


def get(db: Session, org_id: int, pflicht_id: str) -> OrgPflichtStatus | None:
    return db.execute(
        select(OrgPflichtStatus).where(
            OrgPflichtStatus.org_id == org_id,
            OrgPflichtStatus.pflicht_id == pflicht_id,
        )
    ).scalar_one_or_none()


def get_history(
    db: Session, org_id: int, pflicht_id: str | None = None,
) -> Sequence[OrgPflichtStatusHistory]:
    q = select(OrgPflichtStatusHistory).where(OrgPflichtStatusHistory.org_id == org_id)
    if pflicht_id is not None:
        q = q.where(OrgPflichtStatusHistory.pflicht_id == pflicht_id)
    q = q.order_by(OrgPflichtStatusHistory.geaendert_am.desc())
    return db.execute(q).scalars().all()


def upsert(
    db: Session,
    *,
    org_id: int,
    pflicht_id: str,
    status: str,
    status_quelle: str = "manuell",
    naechste_pruefung=None,
    dokumente_links: list | None = None,
    notiz: str | None = None,
    geaendert_durch: int | None = None,
    grund: str | None = None,
) -> OrgPflichtStatus:
    """Erstellt oder aktualisiert den Status.

    History-Eintrag wird IMMER beim Anlegen geschrieben (alt_status=None).
    Bei Update: NUR wenn status oder status_quelle sich geändert haben — vermeidet
    Bloat bei wiederholten Inferenz-Läufen mit identischem Ergebnis.
    """
    existing = get(db, org_id, pflicht_id)
    alt_status = existing.status if existing else None
    alt_quelle = existing.status_quelle if existing else None

    if existing is None:
        row = OrgPflichtStatus(
            org_id=org_id,
            pflicht_id=pflicht_id,
            status=status,
            status_quelle=status_quelle,
            naechste_pruefung=naechste_pruefung,
            dokumente_links=dokumente_links or [],
            notiz=notiz,
        )
        db.add(row)
        db.flush()
        history_needed = True
    else:
        row = existing
        # Diff-Check für History: status oder Quelle geändert?
        history_needed = (row.status != status) or (row.status_quelle != status_quelle)
        row.status = status
        row.status_quelle = status_quelle
        if naechste_pruefung is not None:
            row.naechste_pruefung = naechste_pruefung
        if dokumente_links is not None:
            row.dokumente_links = dokumente_links
        if notiz is not None:
            row.notiz = notiz
        db.flush()

    if history_needed:
        hist = OrgPflichtStatusHistory(
            org_pflicht_status_id=row.id,
            org_id=org_id,
            pflicht_id=pflicht_id,
            alt_status=alt_status,
            alt_status_quelle=alt_quelle,
            neu_status=status,
            neu_status_quelle=status_quelle,
            geaendert_durch=geaendert_durch,
            grund=grund,
        )
        db.add(hist)
        db.flush()
    return row


def override(
    db: Session,
    *,
    org_id: int,
    pflicht_id: str,
    status: str,
    user_id: int,
    grund: str | None = None,
) -> OrgPflichtStatus:
    """User-Override eines bestehenden Status (ADR 0004 Grundprinzip 2).

    Setzt ueberschrieben_durch/_am UND erzeugt History-Eintrag.
    Wenn noch kein Status existiert: legt einen mit Quelle=manuell an.
    """
    existing = get(db, org_id, pflicht_id)
    alt_status = existing.status if existing else None
    alt_quelle = existing.status_quelle if existing else None
    now = datetime.utcnow()

    if existing is None:
        row = OrgPflichtStatus(
            org_id=org_id,
            pflicht_id=pflicht_id,
            status=status,
            status_quelle="manuell",
            ueberschrieben_durch=user_id,
            ueberschrieben_am=now,
        )
        db.add(row)
        db.flush()
    else:
        row = existing
        row.status = status
        row.status_quelle = "manuell"
        row.ueberschrieben_durch = user_id
        row.ueberschrieben_am = now
        db.flush()

    hist = OrgPflichtStatusHistory(
        org_pflicht_status_id=row.id,
        org_id=org_id,
        pflicht_id=pflicht_id,
        alt_status=alt_status,
        alt_status_quelle=alt_quelle,
        neu_status=status,
        neu_status_quelle="manuell",
        geaendert_durch=user_id,
        grund=grund or "User-Override",
    )
    db.add(hist)
    db.flush()
    return row


def bulk_upsert(
    db: Session,
    *,
    org_id: int,
    items: Iterable[dict],
    status_quelle: str = "inferenz",
    geaendert_durch: int | None = None,
    grund: str | None = None,
) -> list[OrgPflichtStatus]:
    """Bulk-Schreiben (typisch nach Inferenz-Engine-Lauf für eine Org).

    items: Iterable von dicts mit mindestens 'pflicht_id' + 'status'.
    Vorhandene Status, die per Override gesetzt wurden (ueberschrieben_durch
    NOT NULL), werden NICHT überschrieben — Inferenz respektiert User-Entscheidungen.
    """
    results: list[OrgPflichtStatus] = []
    for item in items:
        pflicht_id = item["pflicht_id"]
        existing = get(db, org_id, pflicht_id)
        if existing is not None and existing.ueberschrieben_durch is not None:
            # User-Override schützen
            results.append(existing)
            continue
        row = upsert(
            db,
            org_id=org_id,
            pflicht_id=pflicht_id,
            status=item["status"],
            status_quelle=status_quelle,
            naechste_pruefung=item.get("naechste_pruefung"),
            # 'notiz' im Bulk-Kontext = Inferenz-Begründung (Issue #259).
            # Wird im UI als "Auto-Status-Erklärung" angezeigt.
            notiz=item.get("notiz"),
            geaendert_durch=geaendert_durch,
            grund=grund,
        )
        results.append(row)
    return results
