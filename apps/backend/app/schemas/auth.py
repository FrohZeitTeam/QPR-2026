from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    user: UserResponse


class SessionResponse(BaseModel):
    id: int
    device_label: str | None
    user_agent: str | None
    ip_address: str | None
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    is_current: bool


class AccountDeleteRequest(BaseModel):
    confirmation: str  # Must equal "DELETE"


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=8, max_length=512)
