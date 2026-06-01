"""Schemas für das QM-Prüfsiegel (#18, Verzeichnis #230)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class SealResponse(BaseModel):
    """Siegel-Status der eigenen Org (authentifiziert)."""
    eligible: bool
    org_name: str
    pruefteil: str | None = None
    ampel: str
    completed_at: datetime | None = None
    stand: datetime | None = None
    code: str  # öffentlicher Verifikations-Code (Assessment-Token)
    # Opt-In ins öffentliche /siegel-Verzeichnis (Issue #230).
    public_listed: bool = False
    # Bearbeitungsstand 0..1 (Issue #103). UI rendert „x % bearbeitet" und
    # blendet den Create-Button erst ab Mindest-Schwellwert frei.
    progress_pct: float | None = None


class PublicSealResponse(BaseModel):
    """Öffentliche Siegel-Detail-View — id-basiert, mit org-Isolation (#103).

    Bewusst NUR die Felder, die das öffentliche /siegel/[id]-Frontend wirklich
    rendert. ``progress_pct`` bleibt der eigenen Org vorbehalten (interner
    Bearbeitungsstand ist kein Public-Trust-Asset).
    """
    eligible: bool
    org_name: str
    pruefteil: str | None = None
    ampel: str
    stand: datetime | None = None
    code: str


class SealVerifyResponse(BaseModel):
    """Öffentliche Verifikation (kein Login)."""
    valid: bool
    org_name: str
    pruefteil: str | None = None
    stand: datetime | None = None


# ─── Verzeichnis / Opt-In (Issue #230) ───────────────────────────────────────


class SealDirectoryItem(BaseModel):
    """Ein Eintrag im öffentlichen /siegel-Verzeichnis (kein Auth nötig).

    Bewusst minimal: nur was für die Listenansicht + den Deep-Link nach
    /siegel/[code] gebraucht wird. Keine IK-Nummern, keine Adressen jenseits
    von Stadt/Bundesland (das Verzeichnis ist Marketing, keine Auskunftei).
    """
    org_id: int
    name: str
    slug: str
    pruefteil: str | None = None
    ampel: str  # gruen | gelb (rot/grau erscheinen NIE — siehe seal_service)
    bundesland: str | None = None
    city: str | None = None
    last_updated: datetime | None = None
    seal_code: str  # Deep-Link-Token → /siegel/[code]


class SealDirectoryResponse(BaseModel):
    """Paged Liste; Filter werden serverseitig angewendet."""
    items: list[SealDirectoryItem]
    total: int
    page: int
    page_size: int


class SealOptInRequest(BaseModel):
    """Toggle für das öffentliche Verzeichnis."""
    public_seal_optin: bool


class SealOptInResponse(BaseModel):
    public_seal_optin: bool
