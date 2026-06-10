"""Pydantic-Schemas für den Personalstamm (/api/staff)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.staff_member import STAFF_FUNCTIONS


def _valid_functions(fns: list[str]) -> list[str]:
    return [f for f in fns if f in STAFF_FUNCTIONS]


class StaffMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: str | None
    phone: str | None
    functions: list[str]
    primary_qualification: str | None
    qualification_date: date | None
    weiterbildung_ue: int | None
    additional_qualifications: list[dict]
    training_history: list[dict]
    employment_date: date | None
    is_active: bool
    created_at: datetime


class StaffMemberCreateRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    functions: list[str] = Field(default_factory=list)
    primary_qualification: str | None = Field(default=None, max_length=255)
    qualification_date: date | None = None
    weiterbildung_ue: int | None = Field(default=None, ge=0, le=10000)
    additional_qualifications: list[dict] = Field(default_factory=list)
    training_history: list[dict] = Field(default_factory=list)
    employment_date: date | None = None
    is_active: bool = True


class CertificateCreateRequest(BaseModel):
    """Zertifikat aus einer Fortbildung erzeugen.

    Entweder ``training_index`` (Verweis auf einen Eintrag in
    ``training_history``) ODER ``theme``/``date``/``hours`` direkt übergeben.

    A6-Härtung (Schein-Compliance-Schutz): ``referent``, ``inhalte`` und die
    aktive Durchführungs-``bestaetigung`` sind Pflicht — eine Bescheinigung
    ohne benannte Durchführende und Inhalte entsteht nicht mehr per Ein-Klick
    (422 statt Auto-Nachweis).
    """

    training_index: int | None = Field(default=None, ge=0)
    theme: str | None = Field(default=None, max_length=300)
    training_date: date | None = Field(default=None, alias="date")
    hours: float | None = Field(default=None, ge=0, le=10000)
    referent: str = Field(min_length=2, max_length=200)
    inhalte: str = Field(min_length=10, max_length=2000)
    bestaetigung: bool

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("referent", "inhalte")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("darf nicht leer sein")
        return v.strip()

    @field_validator("bestaetigung")
    @classmethod
    def _must_confirm(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError(
                "Die Durchführung muss aktiv bestätigt werden (bestaetigung=true)"
            )
        return v


class CertificateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    qb_key: str | None
    doc_type: str
    title: str
    slot_key: str | None
    status: str
    valid_from: date | None
    size_bytes: int
    sha256: str
    content_type: str
    created_at: datetime


class StaffMemberUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    functions: list[str] | None = None
    primary_qualification: str | None = Field(default=None, max_length=255)
    qualification_date: date | None = None
    weiterbildung_ue: int | None = Field(default=None, ge=0, le=10000)
    additional_qualifications: list[dict] | None = None
    training_history: list[dict] | None = None
    employment_date: date | None = None
    is_active: bool | None = None
