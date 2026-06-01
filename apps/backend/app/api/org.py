from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, Request, Response, UploadFile, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.auth import _set_cookies
from app.core.auth import CurrentContext, get_current_context, require_role, require_usable_org
from app.core.rate_limit import limiter
from app.core.settings import settings
from app.db.session import get_db
from app.repositories import audit_repository, document_repository
from app.repositories.agreement_repository import (
    get_latest_for,
    record as record_agreement,
)
from app.repositories.user_repository import list_org_members
from app.schemas.org import (
    AgreementAcceptRequest,
    AgreementStatusItem,
    MemberInviteRequest,
    MemberRoleUpdateRequest,
    OrgOnboardRequest,
    OrgResponse,
    OrgUpdateRequest,
)
from app.schemas.seal import SealOptInRequest, SealOptInResponse
from app.schemas.user import UserResponse
from app.services import audit_service, org_export_service, org_service

router = APIRouter(prefix="/api/org", tags=["org"])


# ── Helpers ───────────────────────────────────────────────────────────────────

_DOC_TYPE_TO_CURRENT_VERSION = {
    "avv": lambda: settings.current_avv_version,
    "agb": lambda: settings.current_agb_version,
    "datenschutz": lambda: settings.current_privacy_version,
}


def _require_consent(agb_accepted: bool, avv_accepted: bool) -> None:
    """Erzwingt die Pflicht-Zustimmung (AGB/Datenschutz + AVV) serverseitig.

    Gilt für BEIDE Registrierwege (Passwort und Google) gleichermaßen — so kann
    die Zustimmung nicht per Direkt-Request am UI-Gate vorbei umgangen werden,
    und das Zustimmungs-Protokoll bleibt wahrheitsgemäß (Art. 5(2) DSGVO).
    """
    if not (agb_accepted and avv_accepted):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="AGB/Datenschutz und die Auftragsverarbeitung (AVV) müssen "
            "bestätigt werden, bevor ein Konto angelegt werden kann.",
        )


# Tiers die KEIN aktives Abo darstellen (→ Trial-Enforcement greift).
# 'free' = nach Kündigung (billing_service._deactivate) → wieder als Demo behandeln.
# 'standort' bleibt bewusst DRAUSSEN: ein Träger-Standort ist über das Träger-Abo
# freigeschaltet (kein eigener Trial-Countdown, kein Freischalt-Banner).
_FREE_TIERS = {"pilot", "trial", "demo", "free"}


def _is_paid(subscription_tier: str) -> bool:
    return subscription_tier not in _FREE_TIERS


def _trial_fields(org) -> tuple[bool, int]:
    """Berechnet (trial_active, trial_days_left) für eine Org."""
    now = datetime.utcnow()
    if _is_paid(org.subscription_tier):
        # Aktives Abo → immer nutzbar, kein Trial-Countdown relevant
        days_left = 0
        if org.trial_ends_at is not None:
            delta = (org.trial_ends_at - now).total_seconds()
            days_left = max(0, int(delta // 86400))
        return True, days_left
    # Kostenloser Tarif: Trial aktiv solange trial_ends_at in der Zukunft liegt
    if org.trial_ends_at is not None:
        delta = (org.trial_ends_at - now).total_seconds()
        days_left = max(0, int(delta // 86400))
        active = delta > 0
        return active, days_left
    return False, 0


def _org_response(org, db: Session) -> OrgResponse:
    """Baut OrgResponse inkl. avv_accepted-Flag und Trial-Felder."""
    latest_avv = get_latest_for(db, org.id, "avv")
    avv_accepted = (
        latest_avv is not None
        and latest_avv.version == settings.current_avv_version
    )
    data = OrgResponse.model_validate(org)
    data.avv_accepted = avv_accepted
    data.has_logo = bool(getattr(org, "logo_data_url", None))
    trial_active, trial_days_left = _trial_fields(org)
    data.trial_active = trial_active
    data.trial_days_left = trial_days_left
    data.is_demo = org.subscription_tier in _FREE_TIERS
    # Pricing-Tier + Capabilities (Phase 5)
    from app.core import tiers
    data.tier = tiers.normalize_tier(org.subscription_tier)
    data.tier_label = tiers.TIER_LABELS.get(
        data.tier, "Trial" if data.tier == "trial" else data.tier
    )
    data.capabilities = tiers.capabilities_for(org.subscription_tier)
    return data


def _req_meta(request: Request) -> tuple[str | None, str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    device = request.headers.get("x-device-name")
    return ua, ip, device


@router.post("/onboard", status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.login_rate_limit)
def onboard(
    request: Request,
    payload: OrgOnboardRequest,
    response: Response,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    _require_consent(payload.agb_accepted, payload.avv_accepted)
    ua, ip, device = _req_meta(request)
    result = org_service.onboard_organization(
        db,
        org_name=payload.org_name,
        pruefteil=payload.pruefteil,
        email=payload.email,
        password=payload.password,
        first_name=payload.first_name,
        last_name=payload.last_name,
        phone=payload.phone,
        ik_number=payload.ik_number,
        street=payload.street,
        postal_code=payload.postal_code,
        city=payload.city,
        user_agent=ua,
        ip_address=ip,
        device_name=device,
    )
    _set_cookies(response, result["access_token"], result["refresh_token"])

    # Rechtliche Zustimmung bei Registrierung protokollieren (AVV + Datenschutz + AGB
    # zur jeweils aktuellen Version) → avv_accepted=true ab Start, kein Nag-Banner mehr.
    org = result["org"]
    new_user = result["user"]
    for doc_type, get_ver in _DOC_TYPE_TO_CURRENT_VERSION.items():
        try:
            record_agreement(
                db,
                org_id=org.id,
                doc_type=doc_type,
                version=get_ver(),
                accepted_by_user_id=new_user.id,
                ip_address=ip,
                user_agent=ua,
            )
        except Exception:  # pragma: no cover — Protokollierung darf Onboarding nicht brechen
            pass

    # Bestätigungsmail an den neuen Inhaber (sanftes Gate — blockiert das Onboarding
    # nicht, falls SMTP fehlt/fehlschlägt). SMTP-Versand läuft in BackgroundTasks,
    # damit der bis zu 15s langsame smtplib-Roundtrip die Onboard-Response nicht
    # blockiert.
    try:
        from app.services import email_verification_service
        email_verification_service.schedule_verification_email(
            db, new_user, background_tasks
        )
    except Exception:  # pragma: no cover — Mailversand darf Onboarding nie brechen
        pass

    # Initial-Inferenz: damit eine frisch registrierte Org sofort ein nicht-
    # leeres ``org_pflicht_status`` hat (Chat-USP „Was gilt für mich?" muss
    # auch direkt nach Registrierung Treffer liefern). Das Profil enthält zu
    # diesem Zeitpunkt nur die pruefteil-Heuristik (Default-Branche aus
    # org_profil_builder) — der erste Lauf füllt den Status mit Tier-1-/Tier-2-
    # Pflichten anhand der Default-Profil-Annahmen, weitere Aufrufe nach
    # PUT /profil verfeinern automatisch.
    from app.services.inferenz_service import run_inference_safe
    atlas_repo = getattr(request.app.state, "atlas_repo", None)
    run_inference_safe(
        db,
        org.id,
        atlas_repo,
        user_id=new_user.id,
        grund="Atlas-Inferenz (Onboarding)",
    )

    return {"user": UserResponse.model_validate(new_user)}


class OrgOnboardGoogleRequest(BaseModel):
    credential: str = Field(min_length=1)
    org_name: str = Field(min_length=1, max_length=200)
    pruefteil: Literal["1a", "1b"]
    phone: str | None = Field(default=None, max_length=32)
    ik_number: str | None = Field(default=None, max_length=20)
    street: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=10)
    city: str | None = Field(default=None, max_length=120)
    # Pflicht-Zustimmung wie beim Passwort-Onboarding (server-erzwungen).
    agb_accepted: bool = False
    avv_accepted: bool = False


@router.post("/onboard-google", status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.login_rate_limit)
def onboard_google(
    request: Request,
    payload: OrgOnboardGoogleRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Registrierung mit „Mit Google fortfahren": Org anlegen, Inhaber ohne
    Passwort (Login per Google), E-Mail durch Google bereits bestätigt.

    Identität (E-Mail/Name) kommt aus dem verifizierten ID-Token — NICHT aus dem
    Request, damit sie nicht manipulierbar ist. Org-Daten + Rechts-Zustimmung
    (AGB/AVV/Datenschutz) stammen aus dem Formular.
    """
    from app.services import google_auth_service

    _require_consent(payload.agb_accepted, payload.avv_accepted)
    ua, ip, device = _req_meta(request)
    claims = google_auth_service.verify_id_token(payload.credential)
    identity = google_auth_service.identity_from_claims(claims)

    result = org_service.onboard_organization(
        db,
        org_name=payload.org_name,
        pruefteil=payload.pruefteil,
        email=identity["email"],
        password=None,
        first_name=identity["first_name"],
        last_name=identity["last_name"],
        phone=payload.phone,
        ik_number=payload.ik_number,
        street=payload.street,
        postal_code=payload.postal_code,
        city=payload.city,
        user_agent=ua,
        ip_address=ip,
        device_name=device,
        auth_provider="google",
        google_sub=identity.get("sub"),
    )
    _set_cookies(response, result["access_token"], result["refresh_token"])

    org = result["org"]
    new_user = result["user"]
    for doc_type, get_ver in _DOC_TYPE_TO_CURRENT_VERSION.items():
        try:
            record_agreement(
                db,
                org_id=org.id,
                doc_type=doc_type,
                version=get_ver(),
                accepted_by_user_id=new_user.id,
                ip_address=ip,
                user_agent=ua,
            )
        except Exception:  # pragma: no cover — Protokollierung darf Onboarding nicht brechen
            pass

    # Initial-Inferenz analog zum Passwort-Pfad (siehe onboard() oben).
    from app.services.inferenz_service import run_inference_safe
    atlas_repo = getattr(request.app.state, "atlas_repo", None)
    run_inference_safe(
        db,
        org.id,
        atlas_repo,
        user_id=new_user.id,
        grund="Atlas-Inferenz (Onboarding/Google)",
    )

    return {"user": UserResponse.model_validate(new_user)}


@router.get("", response_model=OrgResponse)
def get_org(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    org = org_service.get_org(db, ctx.org_id)
    return _org_response(org, db)


@router.patch("", response_model=OrgResponse)
def patch_org(
    payload: OrgUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    org = org_service.patch_org(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        **payload.model_dump(exclude_none=True),
    )
    return _org_response(org, db)


# ── Logo (für generierte PDFs) ─────────────────────────────────────────────────

_LOGO_TYPES = {"image/png", "image/jpeg", "image/svg+xml"}
_LOGO_MAX_BYTES = 1_500_000  # 1,5 MB


@router.get("/logo")
def get_org_logo(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Liefert die Logo-Data-URL der Org (oder null) — getrennt vom Org-Objekt,
    da potenziell groß."""
    org = org_service.get_org(db, ctx.org_id)
    return {"logo_data_url": getattr(org, "logo_data_url", None)}


@router.post("/logo", response_model=OrgResponse)
async def upload_org_logo(
    file: UploadFile,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Lädt das Org-Logo hoch und speichert es als ``data:``-URL.

    Sicherheits-Hardening (Issue be-sec-01):
    * Der vom Client gemeldete ``content_type`` wird IGNORIERT — entscheidend ist
      ausschließlich der echte Inhaltstyp (Magic-Bytes via libmagic / Header-Check).
    * SVGs werden mit ``defusedxml`` geparst und gegen eine konservative
      Tag-/Attribut-Whitelist gefiltert. Verbotene Tags wie ``<script>``,
      ``<foreignObject>``, ``<iframe>``, ``<image href="…">`` sowie
      Event-Handler (``onload`` & Co.) werden vor dem Einbetten entfernt.
    * Externe URL-Referenzen (``xlink:href``, ``href``) sind nur als reine
      Fragment-Anker (``#id``) erlaubt — schließt SSRF/Tracking-Pixel aus.
    """
    import base64

    from app.services.logo_sanitizer import sanitize_logo

    # 1) Roh-Bytes lesen + Größen-Gate (vor Magic/Parse, um DoS klein zu halten).
    raw = await file.read()
    if len(raw) > _LOGO_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Logo zu groß (max. 1,5 MB).",
        )

    # 2) Magic-Bytes-Erkennung + ggf. SVG-Sanitisierung.
    # ValueError → echte Erkennungs-/Filter-Fehler (Client-Inhalt nicht akzeptabel).
    try:
        real_mime, payload = sanitize_logo(raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Logo abgelehnt: {exc}",
        ) from exc

    # Doppelte Absicherung: Sanitizer darf NUR die erlaubten MIMEs zurückgeben.
    if real_mime not in _LOGO_TYPES:  # pragma: no cover — defense in depth
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Nur PNG, JPEG oder SVG erlaubt.",
        )

    # 3) Speichern als data:-URL (base64) — gefilterter Payload!
    b64 = base64.b64encode(payload).decode("ascii")
    org = org_service.get_org(db, ctx.org_id)
    org.logo_data_url = f"data:{real_mime};base64,{b64}"
    db.commit()
    db.refresh(org)
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id, action="org.logo.upload",
        entity_type="organization", entity_id=org.id,
        payload={"mime": real_mime, "bytes": len(payload)},
    )
    return _org_response(org, db)


@router.delete("/logo", response_model=OrgResponse)
def delete_org_logo(
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    org = org_service.get_org(db, ctx.org_id)
    org.logo_data_url = None
    db.commit()
    db.refresh(org)
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id, action="org.logo.delete",
        entity_type="organization", entity_id=org.id,
    )
    return _org_response(org, db)


@router.get("/members", response_model=list[UserResponse])
def get_members(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return list_org_members(db, ctx.org_id)


class BeraterGrantRequest(BaseModel):
    email: EmailStr


@router.post("/berater", status_code=status.HTTP_201_CREATED)
def grant_berater_access(
    payload: BeraterGrantRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Gibt einem bestehenden Nutzer (per E-Mail) Berater-Zugriff auf DIESE Org (#19).
    Multi-Org-Kanal: der Berater betreut den Mandanten unter seinem eigenen Login.
    Voraussetzung: der Berater hat bereits ein QPR-Konto."""
    from app.repositories.membership_repository import create as create_membership
    from app.repositories.user_repository import get_user_by_email_global

    berater = get_user_by_email_global(db, payload.email)
    if berater is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kein QPR-Konto mit dieser E-Mail gefunden. Der Berater muss sich zuerst registrieren.",
        )
    if berater.org_id == ctx.org_id:
        raise HTTPException(status_code=422, detail="Dieser Nutzer gehört bereits zu Ihrer Organisation.")

    create_membership(db, user_id=berater.id, org_id=ctx.org_id, role="berater", is_primary=False)
    db.commit()
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action="org.berater_granted", entity_type="user", entity_id=berater.id,
        payload={"berater_email": payload.email},
    )
    return {"granted": True, "berater_email": payload.email, "org_id": ctx.org_id}


class StandortCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    pruefteil: Literal["1a", "1b"]
    ik_number: str | None = Field(default=None, max_length=20)
    street: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=10)
    city: str | None = Field(default=None, max_length=120)


@router.post("/standorte", status_code=status.HTTP_201_CREATED)
def create_standort(
    payload: StandortCreateRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Legt einen Standort unter der aktiven Träger-Org an (#100, Multi-Zugang).

    Voraussetzung: aktive Org hat ein bezahltes Multi-Abo und ist selbst ein
    Träger (kein Standort). Der neue Standort wird über das Träger-Abo
    freigeschaltet (kein Eigen-Trial/-Abo) und der anlegende Inhaber wird Mitglied.
    """
    from app.core import tiers
    from app.repositories.membership_repository import create as create_membership
    from app.repositories.organization_repository import create_organization, get_organization_by_id

    ua, ip, _ = _req_meta(request)
    traeger = get_organization_by_id(db, ctx.org_id)
    if traeger is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    if not tiers.is_paid_multi(traeger.subscription_tier):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Standorte anlegen erfordert den Multi-Zugang. Bitte schalten Sie ihn frei.",
        )
    if traeger.parent_org_id is not None:
        raise HTTPException(
            status_code=422,
            detail="Ein Standort kann selbst keine weiteren Standorte anlegen.",
        )

    standort = create_organization(
        db,
        name=payload.name,
        pruefteil=payload.pruefteil,
        ik_number=payload.ik_number,
        street=payload.street,
        postal_code=payload.postal_code,
        city=payload.city,
        subscription_tier="standort",  # kein Eigen-Abo: Hard-Gate läuft über den Träger
        trial_ends_at=None,
        parent_org_id=traeger.id,
    )
    create_membership(db, user_id=ctx.user.id, org_id=standort.id, role="inhaber", is_primary=False)
    db.commit()
    audit_service.log(
        db, user_id=ctx.user.id, org_id=ctx.org_id,
        action="org.standort_created", entity_type="organization", entity_id=standort.id,
        ip_address=ip, user_agent=ua, payload={"name": payload.name, "pruefteil": payload.pruefteil},
    )
    return {"id": standort.id, "name": standort.name, "pruefteil": standort.pruefteil, "parent_org_id": traeger.id}


@router.post("/members/invite", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def invite_member(
    payload: MemberInviteRequest,
    background_tasks: BackgroundTasks,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    _usable: CurrentContext = Depends(require_usable_org),
    db: Session = Depends(get_db),
):
    return org_service.invite_member(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        email=payload.email,
        password=payload.password,  # None → serverseitig generiert
        first_name=payload.first_name,
        last_name=payload.last_name,
        role=payload.role,
        phone=payload.phone,
        background_tasks=background_tasks,
    )


@router.patch("/members/{user_id}", response_model=UserResponse)
def update_member_role(
    user_id: int,
    payload: MemberRoleUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    return org_service.update_member_role(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        target_user_id=user_id,
        role=payload.role,
    )


@router.delete("/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_member(
    user_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    org_service.deactivate_member(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        target_user_id=user_id,
    )
    return None


# ─── Rechtliche Vereinbarungen (AVV / AGB / Datenschutz) ─────────────────────


@router.get("/agreements", response_model=list[AgreementStatusItem])
def get_agreements_status(
    request: Request,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Status aller drei Dokument-Typen: akzeptierte vs. aktuelle Version."""
    result = []
    for doc_type, version_fn in _DOC_TYPE_TO_CURRENT_VERSION.items():
        current_ver = version_fn()
        latest = get_latest_for(db, ctx.org_id, doc_type)
        accepted_ver = latest.version if latest else None
        accepted_at = latest.accepted_at if latest else None
        result.append(
            AgreementStatusItem(
                doc_type=doc_type,
                current_version=current_ver,
                accepted_version=accepted_ver,
                accepted_at=accepted_at,
                up_to_date=(accepted_ver == current_ver),
            )
        )
    return result


@router.post("/agreements/accept", status_code=status.HTTP_201_CREATED)
def accept_agreement(
    request: Request,
    payload: AgreementAcceptRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Nimmt eine Vereinbarung an. Version muss der aktuellen entsprechen."""
    ua, ip, _ = _req_meta(request)
    current_ver = _DOC_TYPE_TO_CURRENT_VERSION[payload.doc_type]()
    if payload.version != current_ver:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Version {payload.version!r} stimmt nicht mit der aktuellen "
                f"Version {current_ver!r} überein"
            ),
        )
    entry = record_agreement(
        db,
        org_id=ctx.org_id,
        doc_type=payload.doc_type,
        version=payload.version,
        accepted_by_user_id=ctx.user.id,
        ip_address=ip,
        user_agent=ua,
    )
    audit_repository.append(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="org.agreement_accept",
        entity_type="org_agreement",
        entity_id=entry.id,
        ip_address=ip,
        user_agent=ua,
        payload={"doc_type": payload.doc_type, "version": payload.version},
    )
    return {"doc_type": entry.doc_type, "version": entry.version, "accepted_at": entry.accepted_at}


# ─── Öffentliches Siegel-Verzeichnis Opt-In (Issue #230) ────────────────────


@router.patch("/seal-optin", response_model=SealOptInResponse)
def patch_seal_optin(
    payload: SealOptInRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Schaltet die Org im öffentlichen /siegel-Verzeichnis sichtbar/unsichtbar.

    Default ist AUS — wir veröffentlichen nichts ungefragt. Nur Inhaber:innen
    dürfen das ändern (keine QMB-Mitarbeitenden), weil es eine
    Außendarstellungs-Entscheidung ist. Beim Anschalten/Abschalten wird ein
    Audit-Eintrag geschrieben.
    """
    from app.services import seal_service

    new_value = seal_service.set_public_optin(db, ctx.org_id, payload.public_seal_optin)
    audit_service.log(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="org.seal_optin",
        entity_type="organization",
        entity_id=ctx.org_id,
        payload={"public_seal_optin": new_value},
    )
    return SealOptInResponse(public_seal_optin=new_value)


# ─── Speicher-Quota-Status ───────────────────────────────────────────────────


@router.get("/usage")
def get_org_usage(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Gibt aktuellen Speicher- und Dokumentenverbrauch der Org zurück."""
    return {
        "document_count": document_repository.count_active(db, ctx.org_id),
        "storage_bytes": document_repository.sum_size_bytes(db, ctx.org_id),
        "max_documents": settings.max_documents_per_org,
        "max_storage_bytes": settings.max_storage_bytes_per_org,
    }


# ─── Bestandssystem-Import: Org-Stammdaten aus CSV (Phase 4) ─────────────────


@router.get("/import/profiles")
def list_import_profiles(
    ctx: CurrentContext = Depends(require_role("inhaber")),
):
    """Listet unterstützte Vendor-Importprofile (Medifox/Vivendi/snap/…).

    Für das Frontend: Dropdown-Optionen + Beispieldatei-Hinweis je Vendor.
    Issue #229 — vendor-spezifische Import-Profile.
    """
    from app.services import vendor_import

    return {"profiles": vendor_import.list_profiles()}


@router.post("/import/stammdaten")
@limiter.limit("10/minute")
async def import_stammdaten_csv(
    request: Request,
    file: UploadFile,
    vendor: Annotated[str | None, Form()] = None,
    apply: Annotated[bool, Form()] = False,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Importiert Org-Stammdaten aus einem CSV-Export der Pflegesoftware.

    Mappt Spalten heuristisch (Vendor-Profil) auf Org-Felder. Standardmäßig
    nur Vorschau (mapped/unmapped). Mit apply=true werden die erkannten Felder
    übernommen. Nur Inhaber. DSGVO: ausschließlich Betriebsstammdaten.
    """
    from app.services import vendor_import

    data = await file.read()
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV zu groß (max. 2 MB).")

    effective_vendor = vendor or getattr(
        org_service.get_org(db, ctx.org_id), "pflegesoftware", None
    )

    # Encoding-Reihenfolge: vendor-spezifischer Default (z. B. CP1252 für
    # MEDIFOX) zuerst, dann robuste Fallbacks. Profile dokumentieren das
    # erwartete Encoding pro Pflegesoftware (Issue #229).
    profile = vendor_import.get_profile(effective_vendor)
    encoding_candidates = []
    seen_enc: set[str] = set()
    for enc in (profile.encoding, "utf-8-sig", "utf-8", "cp1252", "latin-1"):
        norm = (enc or "").lower()
        if norm and norm not in seen_enc:
            seen_enc.add(norm)
            encoding_candidates.append(enc)

    text: str | None = None
    for enc in encoding_candidates:
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise HTTPException(
            status_code=422,
            detail="CSV-Kodierung nicht lesbar (UTF-8/CP1252/Latin-1 erwartet).",
        )

    result = vendor_import.parse_org_csv(text, vendor=effective_vendor)

    applied = False
    if apply and result["mapped"]:
        org_service.patch_org(db, org_id=ctx.org_id, actor=ctx.user, **result["mapped"])
        audit_repository.append(
            db, user_id=ctx.user.id, org_id=ctx.org_id,
            action="org.import_stammdaten", entity_type="organization",
            entity_id=ctx.org_id,
            payload={"vendor": result["vendor"], "fields": sorted(result["mapped"].keys())},
        )
        applied = True

    return {**result, "applied": applied}


# ─── DSGVO: Datenexport (Art. 15/20) ─────────────────────────────────────────


@router.get("/export")
@limiter.limit("5/minute")
def export_org_data(
    request: Request,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """DSGVO-Datenexport Art. 15/20 — liefert alle org-bezogenen Daten als JSON.

    Keine sensiblen Secrets (password_hash, token_hash) im Export.
    Nur Inhaber darf exportieren.
    """
    export = org_export_service.build_export(db, ctx.org_id)

    # Audit-Eintrag
    audit_repository.append(
        db,
        user_id=ctx.user.id,
        org_id=ctx.org_id,
        action="org.data_export",
        entity_type="organization",
        entity_id=ctx.org_id,
    )

    return export


# ─── DSGVO: Org-Löschung/Purge (Art. 17 / §84 SGB X) ────────────────────────


class OrgDeleteRequest(BaseModel):
    confirmation: str


@router.post("/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_org(
    payload: OrgDeleteRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    """Org-Löschung/Purge gemäß Art. 17 DSGVO / §84 SGB X.

    Body: {"confirmation": "LÖSCHEN"}
    Nur Inhaber darf ausführen. Nach Löschung ist kein Login mehr möglich.
    """
    org_service.purge_organization(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        confirmation=payload.confirmation,
    )
    return None
