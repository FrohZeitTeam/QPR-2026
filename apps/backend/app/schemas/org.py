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
    ik_number: str | None = Field(default=None, max_length=20)
    # Anschrift (optional, aber fürs Mappen-Deckblatt empfohlen — sonst Platzhalter)
    street: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=10)
    city: str | None = Field(default=None, max_length=120)
    # Pflicht-Zustimmung bei Registrierung (server-erzwungen, nicht nur UI):
    # AGB+Datenschutz und AVV (Art. 28 DSGVO). Ohne beide → 422, keine Org-Anlage.
    agb_accepted: bool = False
    avv_accepted: bool = False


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

    # Erweiterte Stammdaten
    legal_name: str | None = None
    rechtsform: str | None = None
    ust_id: str | None = None
    register_no: str | None = None
    manager_name: str | None = None
    dsb_name: str | None = None
    dsb_contact: str | None = None
    leitung_name: str | None = None
    leitung_qualifikation: str | None = None
    phone: str | None = None
    website: str | None = None
    billing_email: str | None = None
    billing_address: str | None = None

    # Funktionsträger & Versorgungsprofil
    traeger_name: str | None = None
    leitung_mobil: str | None = None
    stellv_leitung_name: str | None = None
    stellv_leitung_qualifikation: str | None = None
    hygiene_beauftragter: str | None = None
    qmb_name: str | None = None
    versorgungsgebiet: str | None = None
    leistungsspektrum: str | None = None
    pflegesoftware: str | None = None

    # Agreements-Status
    avv_accepted: bool = False

    # E-Mail-Einstellungen
    lifecycle_opt_out: bool = False

    # Eigenes Logo hinterlegt? (Logo selbst über GET /api/org/logo, nicht hier — zu groß)
    has_logo: bool = False

    # Leistungsspektrum-Flags (1a): Spezial-Prüfaspekte AKI/pHKP
    offers_aki: bool = False
    offers_phkp: bool = False

    # Trial / Demo
    trial_ends_at: datetime | None = None
    trial_active: bool = False
    trial_days_left: int = 0
    is_demo: bool = False  # kostenloser/Demo-Tarif → Word gesperrt, PDF mit Wasserzeichen

    # Pricing / Tier (Phase 5)
    tier: str = "free"               # normalisierter Pricing-Tier
    tier_label: str = "Free / Diagnose"
    capabilities: list[str] = []     # freigeschaltete Feature-Capabilities


class OrgUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    pruefteil: Literal["1a", "1b"] | None = None
    ik_number: str | None = Field(default=None, max_length=20)
    street: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=10)
    city: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    contact_email: EmailStr | None = None

    # Erweiterte Stammdaten
    legal_name: str | None = Field(default=None, max_length=255)
    rechtsform: str | None = Field(default=None, max_length=100)
    ust_id: str | None = Field(default=None, max_length=30)
    register_no: str | None = Field(default=None, max_length=100)
    manager_name: str | None = Field(default=None, max_length=255)
    dsb_name: str | None = Field(default=None, max_length=255)
    dsb_contact: str | None = Field(default=None, max_length=255)
    leitung_name: str | None = Field(default=None, max_length=255)
    leitung_qualifikation: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    website: str | None = Field(default=None, max_length=255)
    billing_email: str | None = Field(default=None, max_length=255)
    billing_address: str | None = Field(default=None, max_length=500)

    # Funktionsträger & Versorgungsprofil
    traeger_name: str | None = Field(default=None, max_length=255)
    leitung_mobil: str | None = Field(default=None, max_length=50)
    stellv_leitung_name: str | None = Field(default=None, max_length=255)
    stellv_leitung_qualifikation: str | None = Field(default=None, max_length=255)
    hygiene_beauftragter: str | None = Field(default=None, max_length=255)
    qmb_name: str | None = Field(default=None, max_length=255)
    versorgungsgebiet: str | None = Field(default=None, max_length=500)
    leistungsspektrum: str | None = Field(default=None, max_length=1000)
    pflegesoftware: str | None = Field(default=None, max_length=255)
    offers_aki: bool | None = None
    offers_phkp: bool | None = None


class MemberInviteRequest(BaseModel):
    email: EmailStr
    # password ist optional: fehlt es, wird serverseitig ein sicheres Zufallspasswort
    # erzeugt. Die eingeladene Person kann es danach per "Passwort vergessen" setzen.
    password: str | None = Field(default=None, min_length=10, max_length=128)
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    role: Literal["inhaber", "qmb", "pflegekraft"]
    phone: str | None = Field(default=None, max_length=32)


class MemberRoleUpdateRequest(BaseModel):
    role: Literal["inhaber", "qmb", "pflegekraft"]


# ── Rechtliche Vereinbarungen ─────────────────────────────────────────────────

class AgreementStatusItem(BaseModel):
    doc_type: str
    current_version: str
    accepted_version: str | None
    accepted_at: datetime | None
    up_to_date: bool


class AgreementAcceptRequest(BaseModel):
    doc_type: Literal["avv", "agb", "datenschutz"]
    version: str
