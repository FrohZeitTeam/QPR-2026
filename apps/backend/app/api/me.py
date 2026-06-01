from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.core.rate_limit import limiter
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.repositories import audit_repository
from app.repositories.refresh_token_repository import revoke_all_refresh_sessions_for_user
from app.schemas.user import UserResponse, UserUpdateMe
from app.services import email_verification_service, password_policy

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("", response_model=UserResponse)
def get_me(ctx: CurrentContext = Depends(get_current_context)):
    return ctx.user


@router.post("/resend-verification")
@limiter.limit("3/minute")
def resend_verification(
    request: Request,
    background_tasks: BackgroundTasks,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Schickt dem eingeloggten Nutzer erneut die Bestätigungsmail (sofern noch
    nicht bestätigt). Rate-Limit: 3/Minute.

    SMTP-Versand läuft in BackgroundTasks — der Endpoint kehrt sofort zurück,
    auch wenn der Mailserver Sekunden braucht."""
    if ctx.user.verified_email_at is not None:
        return {"ok": True, "already_verified": True}
    scheduled = email_verification_service.schedule_verification_email(
        db, ctx.user, background_tasks
    )
    return {"ok": True, "sent": scheduled}


class MyOrg(BaseModel):
    org_id: int
    name: str
    pruefteil: str | None = None
    role: str
    is_primary: bool


@router.get("/orgs", response_model=list[MyOrg])
def list_my_orgs(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Alle Orgs, auf die der/die Nutzer:in zugreifen darf (Multi-Org, #19) —
    Heim-Org + betreute Mandanten. Frontend nutzt das für den Org-Wechsler."""
    from app.repositories import membership_repository
    from app.repositories.organization_repository import get_organization_by_id

    out: list[MyOrg] = []
    seen: set[int] = set()
    for m in membership_repository.list_for_user(db, ctx.user.id):
        org = get_organization_by_id(db, m.org_id)
        if org is None:
            continue
        seen.add(m.org_id)
        out.append(MyOrg(
            org_id=m.org_id, name=org.name,
            pruefteil=getattr(org, "pruefteil", None),
            role=m.role, is_primary=m.is_primary,
        ))
    # Defensiv: Heim-Org auch ohne Membership-Zeile sicher enthalten.
    if ctx.user.org_id not in seen:
        org = get_organization_by_id(db, ctx.user.org_id)
        if org is not None:
            out.insert(0, MyOrg(
                org_id=org.id, name=org.name,
                pruefteil=getattr(org, "pruefteil", None),
                role=ctx.user.role, is_primary=True,
            ))
    return out


@router.patch("", response_model=UserResponse)
def update_me(
    payload: UserUpdateMe,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    user = ctx.user
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.first_name is not None:
        user.first_name = payload.first_name
    if payload.last_name is not None:
        user.last_name = payload.last_name
    db.add(user)
    db.commit()
    db.refresh(user)

    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.update_profile",
        entity_type="user",
        entity_id=user.id,
    )
    return user


# ── Passwort ändern (eingeloggt) ──────────────────────────────────────────────

class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=10, max_length=128)


@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    payload: ChangePasswordRequest,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Ändert das Passwort des eingeloggten Users.

    - Verifiziert das aktuelle Passwort.
    - Prüft Policy für das neue Passwort.
    - Revokiert alle Refresh-Sessions (Security-Logout).
    - Audit-Eintrag user.password_change.
    """
    user = ctx.user

    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Aktuelles Passwort ist falsch",
        )

    password_policy.validate(payload.new_password)

    user.password_hash = hash_password(payload.new_password)
    db.add(user)
    db.commit()

    revoke_all_refresh_sessions_for_user(db, user.id)

    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action="user.password_change",
        entity_type="user",
        entity_id=user.id,
    )
    return {"ok": True}


# ── Onboarding-Coach (Issue #232) ────────────────────────────────────────────

@router.post("/onboarding-coach/dismiss", status_code=status.HTTP_200_OK)
def dismiss_onboarding_coach(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Setzt das Dismiss-Flag für den Onboarding-Coach (Walkthrough nach erstem
    Login). Idempotent: erneuter Aufruf bleibt 200, Flag bleibt true.

    Frontend ruft das auf, wenn der/die Nutzer:in „Nicht mehr zeigen" klickt
    oder den letzten Schritt abschließt. ‚Skip' (kurzfristig wegklicken) wird
    bewusst nur in sessionStorage gemerkt — der Coach kommt beim nächsten
    Login zurück, sofern noch nicht dauerhaft dismisst.
    """
    user = ctx.user
    if not user.onboarding_coach_dismissed:
        user.onboarding_coach_dismissed = True
        db.add(user)
        db.commit()
        db.refresh(user)

        audit_repository.append(
            db,
            user_id=user.id,
            org_id=user.org_id,
            action="user.onboarding_coach_dismiss",
            entity_type="user",
            entity_id=user.id,
        )
    return {"ok": True, "onboarding_coach_dismissed": True}


# ── Tutorial-Wizard (Issue #299) ─────────────────────────────────────────────

# Use-Case-Slugs des Wizards. Pydantic-Literal statt CHECK-Constraint, weil
# sich die Liste in den nächsten Sprints noch ändern wird.
TutorialUseCase = Literal[
    "md-prep", "compliance-laufend", "konkrete-frage", "vorlagen", "alles"
]


class TutorialCompletionResponse(BaseModel):
    completed: bool
    use_case: str | None = None
    completed_at: datetime | None = None


class TutorialCompletionRequest(BaseModel):
    # use_case ist optional, weil im Reset-Mode (completed=false) der
    # Frontend-Code nicht zwingend einen Use-Case mitschickt. Bei completed=true
    # MUSS er gesetzt sein — das prüfen wir manuell, damit wir eine sprechende
    # Fehlermeldung liefern können.
    use_case: TutorialUseCase | None = None
    completed: bool = True


@router.get("/tutorial-completion", response_model=TutorialCompletionResponse)
def get_tutorial_completion(
    ctx: CurrentContext = Depends(get_current_context),
):
    """Aktueller Tutorial-Status für den eingeloggten User.

    Frontend nutzt das beim Mount der App, um zu entscheiden, ob der Wizard
    angezeigt wird oder die Haupt-UI direkt erscheint.
    """
    user = ctx.user
    return TutorialCompletionResponse(
        completed=user.tutorial_completed,
        use_case=user.tutorial_use_case,
        completed_at=user.tutorial_completed_at,
    )


@router.put("/tutorial-completion", response_model=TutorialCompletionResponse)
def update_tutorial_completion(
    payload: TutorialCompletionRequest,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Setzt den Tutorial-Status.

    - ``completed=true`` + ``use_case=...``: Wizard abgeschlossen, completed_at
      auf jetzt.
    - ``completed=false``: Reset-Mode — alle drei Felder zurück auf Default
      (Support-Workflow: "Wizard nochmal zeigen").
    """
    user = ctx.user

    if payload.completed:
        if payload.use_case is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="use_case ist erforderlich, wenn completed=true",
            )
        user.tutorial_completed = True
        user.tutorial_use_case = payload.use_case
        user.tutorial_completed_at = datetime.utcnow()
        audit_action = "user.tutorial_complete"
    else:
        user.tutorial_completed = False
        user.tutorial_use_case = None
        user.tutorial_completed_at = None
        audit_action = "user.tutorial_reset"

    db.add(user)
    db.commit()
    db.refresh(user)

    audit_repository.append(
        db,
        user_id=user.id,
        org_id=user.org_id,
        action=audit_action,
        entity_type="user",
        entity_id=user.id,
    )

    return TutorialCompletionResponse(
        completed=user.tutorial_completed,
        use_case=user.tutorial_use_case,
        completed_at=user.tutorial_completed_at,
    )
