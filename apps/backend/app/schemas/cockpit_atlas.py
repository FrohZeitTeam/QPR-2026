"""Schemas für die Atlas-Cockpit-Endpunkte (Issues #247 + #248 + #249 + #250)."""
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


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
