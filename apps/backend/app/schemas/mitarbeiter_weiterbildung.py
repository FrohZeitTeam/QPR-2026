"""Pydantic-Schemas für /api/weiterbildungen (Issue #275).

Tenant-Isolation: ``org_id`` taucht in keinem Request-Schema auf — der API-
Layer setzt sie ausschließlich aus ``ctx.org_id``.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.mitarbeiter_weiterbildung import WEITERBILDUNGS_TYPEN


def _validate_nachweis_url(v: str | None) -> str | None:
    """Akzeptiert nur ``http(s)://`` URLs oder relative Pfade (``/...``).

    Hintergrund: ``nachweis_datei_url`` wird im Frontend direkt als
    ``<a href={...}>`` gerendert. Ohne Schema-Validierung ist
    ``javascript:fetch(...)`` ein XSS-Vektor (Insider: QMB → Inhaber).
    ``rel="noopener"`` schützt **nicht** gegen javascript:-Schemas.
    """
    if v is None or v == "":
        return v
    if not (v.startswith("http://") or v.startswith("https://") or v.startswith("/")):
        raise ValueError(
            "nachweis_datei_url muss http(s)://-URL oder relativer Pfad (/...) sein"
        )
    return v


class WeiterbildungResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    mitarbeiter_id: int
    weiterbildungs_typ: str
    absolviert_am: date
    gueltig_bis: date
    nachweis_datei_url: str | None
    notiz: str | None
    created_at: datetime
    updated_at: datetime


class WeiterbildungCreateRequest(BaseModel):
    mitarbeiter_id: int = Field(gt=0)
    weiterbildungs_typ: str = Field(max_length=32)
    absolviert_am: date
    gueltig_bis: date
    nachweis_datei_url: str | None = Field(default=None, max_length=512)
    notiz: str | None = Field(default=None, max_length=4000)

    @field_validator("weiterbildungs_typ")
    @classmethod
    def _check_typ(cls, v: str) -> str:
        if v not in WEITERBILDUNGS_TYPEN:
            raise ValueError(
                f"weiterbildungs_typ muss einer von {WEITERBILDUNGS_TYPEN} sein"
            )
        return v

    @field_validator("nachweis_datei_url")
    @classmethod
    def _check_url_scheme(cls, v: str | None) -> str | None:
        return _validate_nachweis_url(v)


class WeiterbildungUpdateRequest(BaseModel):
    weiterbildungs_typ: str | None = Field(default=None, max_length=32)
    absolviert_am: date | None = None
    gueltig_bis: date | None = None
    nachweis_datei_url: str | None = Field(default=None, max_length=512)
    notiz: str | None = Field(default=None, max_length=4000)

    @field_validator("weiterbildungs_typ")
    @classmethod
    def _check_typ(cls, v: str | None) -> str | None:
        if v is not None and v not in WEITERBILDUNGS_TYPEN:
            raise ValueError(
                f"weiterbildungs_typ muss einer von {WEITERBILDUNGS_TYPEN} sein"
            )
        return v

    @field_validator("nachweis_datei_url")
    @classmethod
    def _check_url_scheme(cls, v: str | None) -> str | None:
        return _validate_nachweis_url(v)


class WeiterbildungAlert(BaseModel):
    """Eintrag in der Alerts-Liste — bald ablaufende Pflicht-Weiterbildung."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    mitarbeiter_id: int
    mitarbeiter_name: str
    weiterbildungs_typ: str
    gueltig_bis: date
    tage_verbleibend: int
