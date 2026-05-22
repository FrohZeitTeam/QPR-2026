"""Pydantic-Schemas für den Personalstamm (/api/staff)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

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
