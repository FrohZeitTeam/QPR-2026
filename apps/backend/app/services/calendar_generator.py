"""Calendar-Auto-Generation (Issue #250).

Erzeugt aus dem N1-Filter-Output + Frequenz-Metadaten der Atlas-Pflichten
einen Vorab-Kalender mit Fälligkeiten und 90/60/30/Fällig-Mahnungen.

Designentscheidungen:
- Quelle der Fälligkeit:
  1. org_pflicht_status.naechste_pruefung (explizit gesetzt, z.B. nach
     Dokumenten-Upload oder User-Override) → höchste Priorität.
  2. Sonst: Frequenz-basierte Schätzung ab HEUTE (nicht ab created_at —
     created_at der Org ist nicht relevant für eine konkrete Pflicht, und
     org_pflicht_status hat kein passendes Anchor-Datum bis es ein
     erstmaliges Fälligkeits-Set gibt).
- Horizon: konfigurierbar (default 180 Tage). Längere Horizonte erzeugen
  bei jährlichen Pflichten nur ein Set Mahnungen (keine multi-cycle-Expansion
  im MVP — sonst Kalender-Bloat).
- Mahnungen: 90, 60, 30, 0 Tage VOR Fälligkeit. Negative Mahnungen
  (Fälligkeit < heute + 90) werden gefiltert, damit der Kalender keine
  vergangenen Erinnerungen anzeigt.
- Skip-Frequenzen: woechentlich/taeglich → kein Mehrwert im Kompass-UI
  (würde nur Lärm verursachen). anlassbezogen/kontinuierlich → kein Auto-Pfad,
  wird ausschließlich über Trigger-Workflows verwaltet.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, timedelta
from typing import Any, Literal

from sqlalchemy.orm import Session

from app.atlas import AtlasFilter
from app.atlas.loader import AtlasRepository
from app.repositories import org_pflicht_status_repository as status_repo
from app.services.org_profil_builder import build_org_profil_from_db


# Mahn-Offsets in Tagen VOR der Fälligkeit
_MAHN_OFFSETS: list[tuple[int, str]] = [
    (90, "90tage"),
    (60, "60tage"),
    (30, "30tage"),
    (0, "faellig"),
]

MahnTyp = Literal["faellig", "30tage", "60tage", "90tage"]


# Frequenz → Tage-Offset. None heißt: keine automatische Folge-Fälligkeit
# (= einmalig, anlassbezogen, kontinuierlich, hochfrequente Skips).
_FREQ_TO_DAYS: dict[str, int | None] = {
    "einmalig": None,
    "jaehrlich": 365,
    "halbjaehrlich": 180,
    "quartal": 90,
    "quartalsweise": 90,
    "monatlich": 30,
    "woechentlich": None,    # MVP-Skip — würde Kalender fluten
    "taeglich": None,        # MVP-Skip — siehe oben
    "anlassbezogen": None,   # Trigger-getrieben, keine Auto-Mahnung
    "kontinuierlich": None,  # laufend, keine diskreten Fälligkeiten
    "alle-2-jahre": 730,
    "alle-3-jahre": 1095,
    "alle-5-jahre": 1825,
}


@dataclass
class CalendarEntry:
    pflicht_id: str
    titel: str
    faellig_am: date
    mahn_typ: MahnTyp
    verantwortlich: list[str]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["faellig_am"] = self.faellig_am.isoformat()
        return d


def _estimate_faelligkeit(freq: str, today: date) -> date | None:
    """Schätzt nächste Fälligkeit ab heute auf Basis der Frequenz.
    None wenn die Frequenz keine Auto-Fälligkeit hergibt."""
    offset = _FREQ_TO_DAYS.get(freq)
    if offset is None:
        return None
    return today + timedelta(days=offset)


def generate_calendar_for_org(
    repo: AtlasRepository,
    db: Session,
    org_id: int,
    horizon_days: int = 180,
    today: date | None = None,
) -> list[CalendarEntry]:
    """Generiert Kalender-Einträge für die Org innerhalb des Horizonts.

    Args:
        repo: AtlasRepository (aus app.state.atlas_repo)
        db: Session
        org_id: aktuelle Org
        horizon_days: Lookahead-Fenster in Tagen (Default 180)
        today: Override für Tests (Default date.today())

    Returns:
        Liste von CalendarEntry, sortiert nach faellig_am (ascending) und
        dann nach pflicht_id für stabile Reihenfolge.
    """
    today = today or date.today()
    horizon_end = today + timedelta(days=horizon_days)

    profil = build_org_profil_from_db(db, org_id)
    filt = AtlasFilter(repo)
    relevante = filt.relevante_pflichten(profil)

    status_rows = status_repo.get_by_org(db, org_id)
    # O(1)-Dict für status-Lookup — vermeidet O(N²) bei 200 Pflichten × 200 status_rows
    status_by_pflicht = {s.pflicht_id: s for s in status_rows}
    naechste_by_pflicht = {
        pid: s.naechste_pruefung for pid, s in status_by_pflicht.items()
        if s.naechste_pruefung is not None
    }

    # Vokabular-Drift: unbekannte Frequenzen einmal pro Run loggen statt silent skip
    import logging
    _logger = logging.getLogger(__name__)
    unbekannte_freqs: set[str] = set()

    entries: list[CalendarEntry] = []
    for fp in relevante:
        pflicht = fp.pflicht
        # Status „nicht-erforderlich" wird in calendar ignoriert — entlastete
        # Pflichten haben keine Fälligkeit.
        status_row = status_by_pflicht.get(pflicht.id)
        if status_row is not None and status_row.status == "nicht-erforderlich":
            continue

        # 1) explizite naechste_pruefung gewinnt
        faellig_am = naechste_by_pflicht.get(pflicht.id)
        # 2) sonst Frequenz-basierte Schätzung
        if faellig_am is None:
            freq = pflicht.pflicht.frequenz
            faellig_am = _estimate_faelligkeit(freq, today)
            # Unbekannte Frequenz (nicht im _FREQ_TO_DAYS-Map) → Vokabular-Drift!
            if faellig_am is None and freq not in _FREQ_TO_DAYS:
                unbekannte_freqs.add(freq)
        if faellig_am is None:
            continue  # Pflicht ohne Auto-Pfad (einmalig/kontinuierlich/etc.)

        # Mahnungen erzeugen, alle die im Horizon liegen und >= heute
        for offset_days, mahn_typ in _MAHN_OFFSETS:
            mahn_date = faellig_am - timedelta(days=offset_days)
            if mahn_date < today or mahn_date > horizon_end:
                continue
            entries.append(CalendarEntry(
                pflicht_id=pflicht.id,
                titel=pflicht.titel,
                faellig_am=mahn_date,
                mahn_typ=mahn_typ,
                verantwortlich=list(pflicht.pflicht.verantwortlich),
            ))

    entries.sort(key=lambda e: (e.faellig_am, e.pflicht_id, e.mahn_typ))

    if unbekannte_freqs:
        _logger.warning(
            "calendar_generator: %d Pflicht(en) mit unbekannter Frequenz übersprungen — "
            "Atlas-Vokabular-Drift? Werte: %s. Bitte _FREQ_TO_DAYS in calendar_generator.py "
            "ergänzen.",
            len(unbekannte_freqs), sorted(unbekannte_freqs),
        )

    return entries
