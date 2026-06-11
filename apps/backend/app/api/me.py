from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context
from app.core.rate_limit import limiter
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.audit_log import AuditLog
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


# ─── Aktivitäts-Feed (Dashboard) ──────────────────────────────────────────────
#
# Speist die „Aktivität"-Karte auf dem Lage-Dashboard aus dem echten Audit-Log
# (R15: vorher zeigte das Frontend einen erfundenen „Beispiel-Stream").
# Sicherheits-/System-Telemetrie bleibt draußen — der Feed zeigt Arbeit.

_ACTIVITY_HIDDEN_PREFIXES: tuple[str, ...] = (
    "user.login",
    "user.logout",
    "user.refresh_reuse_detected",
    "user.password_change",
    "research.",
    "atlas.reife_override",
    "backup_completed",
    "digest.sent",
)

_ACTIVITY_LABELS: dict[str, str] = {
    "document.generate": "Dokument erzeugt",
    "document.upload": "Dokument hochgeladen",
    "document.update": "Dokument aktualisiert",
    "document.delete": "Dokument gelöscht",
    "document.reminder_sent": "Dokument-Erinnerung versendet",
    "delegation.create": "Delegation erstellt",
    "delegation.confirm": "Delegation bestätigt",
    "delegation.public_upload": "Nachweis über Upload-Link eingegangen",
    "staff.create": "Mitarbeiter:in angelegt",
    "staff.update": "Mitarbeiter:in aktualisiert",
    "staff.delete": "Mitarbeiter:in entfernt",
    "staff.certificate.create": "Schulungszertifikat erstellt",
    "staff.bestellung.create": "Bestellungsurkunde erstellt",
    "protokoll.team.create": "Teamsitzungs-Protokoll erstellt",
    "protokoll.schulung.create": "Schulungsprotokoll erstellt",
    "weiterbildung.create": "Weiterbildung dokumentiert",
    "weiterbildung.update": "Weiterbildung aktualisiert",
    "weiterbildung.delete": "Weiterbildung entfernt",
    "weiterbildung.alert_sent": "Weiterbildungs-Erinnerung versendet",
    "readiness.create": "Readiness-Check gestartet",
    "readiness.answer": "Readiness-Antwort gespeichert",
    "readiness.complete": "Readiness-Check abgeschlossen",
    "readiness.rename": "Readiness-Check umbenannt",
    "intake.response": "Bestandsaufnahme beantwortet",
    "pruefung.termin.create": "Prüfungstermin gesetzt",
    "pruefung.termin.update": "Prüfungstermin geändert",
    "pruefung.termin.delete": "Prüfungstermin entfernt",
    "mappe.snapshot_created": "Mappen-Snapshot erstellt",
    "mappe.snapshot_deleted": "Mappen-Snapshot gelöscht",
    "mappe.share_confirmed": "Mappen-Freigabe bestätigt",
    "mappe.share_downloaded": "Prüfungsmappe heruntergeladen",
    "mappe.share_revoked": "Mappen-Freigabe widerrufen",
    "auto_pilot.run_now": "Auto-Pilot manuell gestartet",
    "auto_pilot.job_aktiviert": "Auto-Pilot-Job aktiviert",
    "auto_pilot.job_deaktiviert": "Auto-Pilot-Job deaktiviert",
    "auto_pilot.dguv_aushaenge_run": "DGUV-Aushänge automatisch erzeugt",
    "case.create": "Fall dokumentiert",
    "event.create": "Ereignis erfasst",
    "event.update": "Ereignis aktualisiert",
    "event.status_change": "Ereignis-Status geändert",
    "event_action.create": "Maßnahme zu Ereignis angelegt",
    "event_action.update": "Maßnahme zu Ereignis aktualisiert",
    "profil.update": "Profil aktualisiert",
    "org.update": "Stammdaten aktualisiert",
    "org.import_stammdaten": "Stammdaten importiert",
    "org.agreement_accept": "Vereinbarung akzeptiert",
    "org.branding.update": "Branding angepasst",
    "org.branding.logo.upload": "Logo hochgeladen",
    "org.branding.logo.delete": "Logo entfernt",
    "org.logo.delete": "Logo entfernt",
    "org.seal_optin": "Prüfsiegel aktiviert",
    "org.data_export": "Datenexport erstellt",
    "billing.plan_changed": "Tarif geändert",
    "billing.subscription_cancelled": "Abo gekündigt",
    "user.update_profile": "Benutzerprofil aktualisiert",
    "user.onboarding_coach_dismiss": "Einführungs-Coach beendet",
    "user.tutorial_complete": "Produkt-Tour abgeschlossen",
    "user.tutorial_reset": "Produkt-Tour neu gestartet",
    "doc.release_failed": "Dokument-Freigabe fehlgeschlagen",
}

# Best-effort-Detail aus payload_json — nur sprechende Felder, keine IDs.
_ACTIVITY_DETAIL_KEYS: tuple[str, ...] = (
    "titel", "title", "name", "label", "template", "doc_type", "typ",
    "weiterbildungs_typ", "thema", "rolle", "termin", "file_name", "filename",
)


def _activity_label(action: str) -> str:
    if action in _ACTIVITY_LABELS:
        return _ACTIVITY_LABELS[action]
    # Fallback für künftige Actions: "mappe.foo_bar" → "Mappe foo bar"
    head, _, tail = action.partition(".")
    tail = (tail or head).replace("_", " ").replace(".", " · ")
    return f"{head.capitalize()} {tail}".strip()


def _activity_detail(payload: dict | None) -> str | None:
    if not isinstance(payload, dict):
        return None
    for key in _ACTIVITY_DETAIL_KEYS:
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()[:120]
    return None


class ActivityItemRead(BaseModel):
    id: int
    action: str
    label: str
    detail: str | None = None
    at: datetime


@router.get("/activity", response_model=list[ActivityItemRead])
def my_activity(
    limit: int = 5,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Letzte sichtbare Org-Aktivitäten aus dem Audit-Log (für das Dashboard)."""
    limit = max(1, min(limit, 20))
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.org_id == ctx.org_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(60)
        .all()
    )
    items: list[ActivityItemRead] = []
    for r in rows:
        if any(r.action.startswith(p) for p in _ACTIVITY_HIDDEN_PREFIXES):
            continue
        items.append(
            ActivityItemRead(
                id=r.id,
                action=r.action,
                label=_activity_label(r.action),
                detail=_activity_detail(r.payload_json),
                at=r.created_at,
            )
        )
        if len(items) >= limit:
            break
    return items
