from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    phone: str | None
    first_name: str
    last_name: str
    org_id: int
    role: str
    is_active: bool
    created_at: datetime
    # Intern das Datum (aus dem ORM), nach außen nur das Flag (#E-Mail-Verifikation).
    verified_email_at: datetime | None = Field(default=None, exclude=True)
    # Onboarding-Coach (#232): wenn true, blendet das Frontend den Walkthrough aus.
    onboarding_coach_dismissed: bool = False
    # R&D-Admin-Flag — Frontend gibt darauf z.B. Zugang zur /admin/research-Page frei.
    # Default false: jeder normale Kunde sieht den Admin-Bereich nicht.
    is_admin: bool = False
    # Tutorial-Wizard (#299): Frontend liest beim Mount, ob der Wizard schon
    # durchlaufen wurde und welcher Use-Case gewählt wurde.
    tutorial_completed: bool = False
    tutorial_use_case: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def verified_email(self) -> bool:
        return self.verified_email_at is not None


class UserUpdateMe(BaseModel):
    phone: str | None = Field(default=None, max_length=32)
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
