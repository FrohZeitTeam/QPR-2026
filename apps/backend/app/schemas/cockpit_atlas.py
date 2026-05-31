"""Schemas für die Atlas-Cockpit-Endpunkte (Issues #247 + #248 + #249 + #250 + #253 + #259)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


# Erlaubte Werte für status_repo.override(...) — synchron mit dem CHECK im
# Modell-Kommentar und dem Wertesatz der UI-Status-Dropdown.
StatusValue = Literal[
    "erforderlich",
    "erfuellt",
    "nicht-erforderlich",
    "anlassbezogen",
    "klaerung-noetig",
    "in-arbeit",
]


class PflichtMitStatus(BaseModel):
    """Eine vom Atlas gefilterte Pflicht inkl. (optionalem) Org-spezifischem Status."""

    id: str
    titel: str
    kategorie: str
    # Status aus org_pflicht_status, sofern bereits Inferenz/Override gelaufen.
    # None heißt: noch nie evaluiert (UI rendert dann z.B. "neu" oder "ausstehend").
    status: str | None = None
    # inferenz | manuell | dokument-import | ki-dialog | default | None
    status_quelle: str | None = None
    naechste_pruefung: date | None = None
    # True wenn AtlasFilter ein für die Pflicht relevantes Profil-Feld als leer
    # erkannt hat — UI kann dann gezielt zur Profil-Vervollständigung auffordern.
    profil_unvollstaendig: bool = False
    # Tier-Klassifikation aus scope/inventar.yaml (Issue #253). 'A' / 'B' / 'C'
    # oder None wenn nicht im Long-List-Inventar.
    tier: Literal["A", "B", "C"] | None = None
    # Begründung aus der letzten Inferenz-Engine-Antwort (Issue #259).
    # NUR befüllt wenn status_quelle == 'inferenz'. Sonst None.
    inferenz_begruendung: str | None = None


class OverrideRequest(BaseModel):
    """User-Override eines Pflicht-Status (Issue #259).

    pflicht_id muss aus dem aktiven Atlas-Repo stammen — sonst 422.
    grund ist optional, wird aber stark empfohlen (Audit-Trail).
    """

    pflicht_id: str = Field(min_length=1, max_length=120)
    status: StatusValue
    grund: str | None = Field(default=None, max_length=2000)


class StatusHistoryEntry(BaseModel):
    """Eine Zeile aus org_pflicht_status_history (Issue #259)."""

    id: int
    alt_status: str | None
    alt_status_quelle: str | None
    neu_status: str
    neu_status_quelle: str
    # User-Email statt opaker user_id — UI braucht "wer war's", nicht eine Zahl.
    # None wenn der ändernde User inzwischen gelöscht wurde (ON DELETE SET NULL).
    geaendert_durch: str | None
    grund: str | None
    geaendert_am: datetime


class InferenzRunResult(BaseModel):
    """Ergebnis-Summary eines Inferenz-Laufs für eine Org."""

    count_evaluated: int  # so viele Pflichten lieferte InferenceEngine ein Ergebnis
    count_upserted: int  # so viele neue/aktualisierte org_pflicht_status-Zeilen
    count_overrides_geschuetzt: int  # bestehende User-Overrides wurden NICHT überschrieben
    count_klaerung_noetig: int  # status_vorschlag = klaerung-noetig oder profil_unvollstaendig


class ComplianceScore(BaseModel):
    """Compliance-Score (Issue #249) — Org-Reife auf Basis Atlas-Filter + Status."""

    # null wenn keine bewertbare Pflicht (alle relevanten Pflichten haben neutralen
    # Status nicht-erforderlich/klaerung-noetig) — UI rendert dann „—" statt 0%.
    score_prozent: int | None = Field(default=None, ge=0, le=100)
    relevante_pflichten: int
    bewertbare_pflichten: int
    erfuellte_pflichten: int
    # status → count (z.B. {'erfuellt': 12, 'erforderlich': 4, 'offen': 47})
    status_verteilung: dict[str, int]
    branchen_median: int = Field(ge=0, le=100)
    # Klarer Mock-Marker für die UI — Issue #262 ersetzt mit 'benchmark_db'.
    # UI MUSS einen 'Orientierungswert'-Disclaimer rendern wenn Quelle = 'mock'.
    branchen_median_quelle: str = "mock"
    # 'nicht-bewertbar' | 'median' | 'besser-als-median-um-N-prozentpunkte' |
    # 'schlechter-als-median-um-N-prozentpunkte'
    vergleich: str


class CalendarEntryOut(BaseModel):
    """Ein Mahn-/Fälligkeits-Eintrag aus dem Auto-Generator (Issue #250)."""

    pflicht_id: str
    titel: str
    faellig_am: date
    mahn_typ: Literal["faellig", "30tage", "60tage", "90tage"]
    verantwortlich: list[str]
