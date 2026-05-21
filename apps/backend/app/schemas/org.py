from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrgOnboardRequest(BaseModel):
    org_name: str = Field(min_length=1, max_length=200)
    pruefteil: Literal["1a", "1b"]
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=32)


class OrgResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    pruefteil: str
    ik_number: str | None
    street: str | None
    postal_code: str | None
    city: str | None
    country: str
    contact_email: str | None
    subscription_tier: str
    is_active: bool
    created_at: datetime


class OrgUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    pruefteil: Literal["1a", "1b"] | None = None
    ik_number: str | None = Field(default=None, max_length=20)
    street: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=10)
    city: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    contact_email: EmailStr | None = None


class MemberInviteRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    role: Literal["inhaber", "qmb", "pflegekraft"]
    phone: str | None = Field(default=None, max_length=32)


class MemberRoleUpdateRequest(BaseModel):
    role: Literal["inhaber", "qmb", "pflegekraft"]
