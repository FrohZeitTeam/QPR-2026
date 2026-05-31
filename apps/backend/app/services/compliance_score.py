"""Compliance-Score-Service (Issue #249).

Berechnet für eine Org einen einfachen Compliance-Score auf Basis der
N1-gefilterten relevanten Pflichten und der in org_pflicht_status hinterlegten
Status. „Erfüllt" zählt streng — alles andere ist offene Arbeit für den QMB.

Designentscheidungen:
- Score = erfüllt / (relevant - nicht-erforderlich - klaerung-noetig)
  * „nicht-erforderlich" ist eine bewusste Entlastung der Org und darf den
    Score nicht künstlich drücken (sonst sinkt der Score, wenn Orgs ehrlich
    pflegen).
  * „klaerung-noetig" raus, weil der Status unbestimmt ist — wir wollen keine
    Pflichten in den Nenner zwingen, deren Relevanz noch offen ist.
- Status ohne Eintrag in org_pflicht_status (also Pflicht erkannt, aber noch
  nie evaluiert) zählen als „offen" → drücken den Score. Das ist Absicht:
  initialer Score einer frischen Org soll niedrig sein, damit das UI Druck
  aufbaut zur Inferenz-Pflege.
- Branchen-Median ist HEUTE ein Mock (Issue #262 ersetzt das durch echte
  benchmark_db-Abfragen). Mock-Werte sind plausibel kalibriert auf
  Pflege-Branchenrealität (FAV-internes Bauchgefühl, kein Benchmark).
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.atlas import AtlasFilter
from app.atlas.loader import AtlasRepository
from app.repositories import org_pflicht_status_repository as status_repo
from app.services.org_profil_builder import build_org_profil_from_db


# Status, die als „erfüllt" zählen (Zähler im Score)
_ERFUELLT_STATUS = {"erfuellt"}

# Status, die NICHT in den Nenner gehen (entlastend / unbestimmt)
_NEUTRAL_STATUS = {"nicht-erforderlich", "klaerung-noetig"}


# Branchen-Median-Mock — bis Issue #262 echte Daten liefert.
# Werte spiegeln eine grobe Erwartung an Reifegrad eines Standard-Pflegedienstes
# vor MD-Prüfung. Bewusst konservativ (50–70 %), damit der UI-Vergleichsstring
# auch für gut gepflegte Orgs einen positiven Anker liefert.
_BRANCHEN_MEDIAN_MOCK: dict[str, int] = {
    "pflege-ambulant": 64,
    "pflege-stationaer": 58,
    "pflege-tagespflege": 60,
    "pflege-nachtpflege": 55,
    "pflege-kurzzeit": 56,
    "pflege-intensiv": 52,
    "pflege-betreutes-wohnen": 62,
}
_BRANCHEN_MEDIAN_DEFAULT = 60  # Fallback, wenn keine bekannte Branche


def _median_for_profil(branchen: list[str]) -> int:
    """Liefert den Mock-Median für die erste bekannte Branche der Org.
    Reihenfolge der Branchen aus profil wird respektiert (häufiger Fall:
    nur eine Branche). Mehr-Branchen-Orgs nutzen die erste mit Match."""
    for b in branchen:
        if b in _BRANCHEN_MEDIAN_MOCK:
            return _BRANCHEN_MEDIAN_MOCK[b]
    return _BRANCHEN_MEDIAN_DEFAULT


def _vergleich_string(score: int | None, median: int) -> str:
    """Erzeugt einen menschen-lesbaren Vergleichs-String fürs UI.

    Score=None signalisiert „nicht bewertbar" (alle Pflichten neutral) — dann
    KEIN Vergleichs-Statement, sondern ehrlicher Marker. Verhindert die UX-Falle
    „Org pflegt Inferenz sauber → sieht 'schlechter als Median um 64 Punkte'".
    """
    if score is None:
        return "nicht-bewertbar"
    diff = score - median
    if diff == 0:
        return "median"
    if diff > 0:
        return f"besser-als-median-um-{diff}-prozentpunkte"
    return f"schlechter-als-median-um-{abs(diff)}-prozentpunkte"


def calculate_org_score(
    repo: AtlasRepository, db: Session, org_id: int,
) -> dict[str, Any]:
    """Berechnet den Compliance-Score für eine Org.

    Returns:
        dict mit Keys:
            score_prozent: int 0-100
            relevante_pflichten: int (aus AtlasFilter)
            bewertbare_pflichten: int (relevant abzüglich neutraler Status)
            erfuellte_pflichten: int
            status_verteilung: dict[status → count] (inkl. 'offen' für ohne Eintrag)
            branchen_median: int (Mock — Issue #262 ersetzt)
            vergleich: str (UI-Anker, z.B. 'besser-als-median-um-7-prozentpunkte')
    """
    profil = build_org_profil_from_db(db, org_id)
    filt = AtlasFilter(repo)
    relevante = filt.relevante_pflichten(profil)
    relevante_ids = {fp.pflicht.id for fp in relevante}
    relevante_count = len(relevante_ids)

    status_rows = status_repo.get_by_org(db, org_id)
    # Nur Status für RELEVANTE Pflichten zählen — wenn eine Pflicht nicht mehr
    # im Geltungsbereich liegt (z.B. nach Profil-Änderung), darf sie den Score
    # nicht beeinflussen.
    status_by_pflicht = {
        s.pflicht_id: s.status for s in status_rows
        if s.pflicht_id in relevante_ids
    }

    # Verteilung: für jede relevante Pflicht entweder ihr Status oder „offen"
    verteilung: dict[str, int] = {}
    for pid in relevante_ids:
        key = status_by_pflicht.get(pid, "offen")
        verteilung[key] = verteilung.get(key, 0) + 1

    # Nenner: relevant minus neutrale Status
    neutral_count = sum(verteilung.get(s, 0) for s in _NEUTRAL_STATUS)
    bewertbare = relevante_count - neutral_count
    erfuellte = sum(verteilung.get(s, 0) for s in _ERFUELLT_STATUS)

    # Score=None statt 0 wenn nichts bewertbar — vermeidet UX-Bestrafung von Orgs,
    # die ehrlich alle Pflichten als 'nicht-erforderlich' inferiert haben.
    if bewertbare <= 0:
        score: int | None = None
    else:
        raw = int(round(erfuellte * 100 / bewertbare))
        score = max(0, min(100, raw))

    median = _median_for_profil(profil.branche)
    vergleich = _vergleich_string(score, median)

    return {
        "score_prozent": score,
        "relevante_pflichten": relevante_count,
        "bewertbare_pflichten": bewertbare,
        "erfuellte_pflichten": erfuellte,
        "status_verteilung": verteilung,
        "branchen_median": median,
        "branchen_median_quelle": "mock",  # Issue #262 ersetzt mit echter benchmark_db
        "vergleich": vergleich,
    }
