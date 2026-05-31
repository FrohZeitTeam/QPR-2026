"""Schemas für die Atlas-Cockpit-Endpunkte (Issues #247 + #248)."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel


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
